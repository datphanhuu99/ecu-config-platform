#!/usr/bin/env python3
"""
ECU Hardware Simulator (Virtual UART Bi-directional Simulator)
--------------------------------------------------------------
Script này đóng vai trò như một mạch ECU ảo, kết nối vào cổng Serial ảo (PTY)
để mô phỏng giao tiếp 2 chiều (Bi-directional UART):

1. Chiều TX (Backend -> ECU):
   - Nhận gói tin từ Backend / Web Platform.
   - Giải mã COBS và kiểm tra tính toàn vẹn dữ liệu (CRC16/CCITT-FALSE).
   - Hiển thị chi tiết Command ID, chiều dài và nội dung Payload.

2. Chiều RX (ECU -> Backend):
   - Chế độ Auto-ACK: Tự động phản hồi gói tin ACK lên Backend khi nhận lệnh hợp lệ.
   - Chế độ Interactive: Gõ lệnh trực tiếp trong console (send, ack, telemetry, v.v.).
   - Chế độ Periodic Telemetry: Tự động phát gói tin đo lường định kỳ lên Backend.
   - Chế độ One-shot Send: Gửi 1 gói tin từ dòng lệnh rồi thoát (--send-cmd).

Sử dụng kết hợp với `socat` trên Linux / WSL.
"""

import sys
import time
import argparse
import threading
from typing import Optional, Tuple
import serial


# ============================================================================
# PROTOCOL CODEC (COBS + CRC16 CCITT-FALSE + FRAME BUILDER)
# ============================================================================

def cobs_encode(data: bytes) -> bytes:
    """
    Mã hóa COBS (Consistent Overhead Byte Stuffing).
    Tự động thêm byte phân tách frame 0x00 vào cuối chuỗi mã hóa.
    """
    encoded = bytearray()
    encoded.append(0x00)  # Placeholder cho mã đầu tiên
    code_idx = 0
    code = 1

    for byte in data:
        if byte == 0:
            encoded[code_idx] = code
            encoded.append(0x00)
            code_idx = len(encoded) - 1
            code = 1
        else:
            encoded.append(byte)
            code += 1
            if code == 0xFF:
                encoded[code_idx] = code
                encoded.append(0x00)
                code_idx = len(encoded) - 1
                code = 1

    encoded[code_idx] = code
    encoded.append(0x00)  # Delimiter 0x00 kết thúc frame
    return bytes(encoded)


def cobs_decode(data: bytes) -> bytes:
    """
    Giải mã COBS (Consistent Overhead Byte Stuffing).
    Loại bỏ byte phân tách frame 0x00 ở cuối trước khi decode.
    """
    data = data.rstrip(b'\x00')
    if not data:
        return b""

    decoded = bytearray()
    idx = 0
    total = len(data)

    while idx < total:
        code = data[idx]
        if code == 0:
            break
        idx += 1
        for _ in range(code - 1):
            if idx < total:
                decoded.append(data[idx])
                idx += 1
        if code < 0xFF and idx < total:
            decoded.append(0)

    return bytes(decoded)


def calc_crc16_ccitt_false(data: bytes) -> int:
    """
    Tính mã CRC-16/CCITT-FALSE
    - Polynomial: 0x1021
    - Initial Value: 0xFFFF
    """
    crc = 0xFFFF
    for b in data:
        crc ^= (b << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def build_frame(cmd: int, data: bytes = b"") -> bytes:
    """
    Đóng gói frame theo chuẩn:
    [CMD (1B)] + [Length (2B Big-Endian)] + [Data (nB)] + [CRC16 (2B Big-Endian)]
    sau đó mã hóa COBS (kết thúc bằng byte 0x00).
    """
    if not (0 <= cmd <= 0xFF):
        raise ValueError(f"CMD phải nằm trong khoảng 0-255 (1 byte), nhận được: {cmd}")
    length = len(data)
    if length > 0xFFFF:
        raise ValueError(f"Data vượt quá chiều dài tối đa 65535 bytes, nhận được: {length}")

    frame = bytearray()
    # 1. CMD (1 byte)
    frame.extend(cmd.to_bytes(1, byteorder='big'))
    # 2. Length (2 bytes Big-Endian)
    frame.extend(length.to_bytes(2, byteorder='big'))
    # 3. Data
    frame.extend(data)
    # 4. CRC16/CCITT-FALSE (2 bytes Big-Endian)
    crc = calc_crc16_ccitt_false(frame)
    frame.extend(crc.to_bytes(2, byteorder='big'))

    # 5. Mã hóa COBS
    return cobs_encode(bytes(frame))


def parse_hex_payload(payload_str: str) -> bytes:
    """
    Chuyển đổi chuỗi hex từ người dùng nhập thành bytes.
    Hỗ trợ các định dạng:
      - "0DAC", "0D AC", "0d ac"
      - "0x0D 0xAC", "0x0DAC"
      - Chuỗi rỗng -> b""
    """
    s = payload_str.strip()
    if not s:
        return b""

    cleaned = s.replace(",", " ").replace("0x", " ").replace("0X", " ")
    parts = cleaned.split()
    if len(parts) > 1:
        try:
            return bytes(int(p, 16) for p in parts)
        except ValueError:
            pass

    hex_str = "".join(parts)
    if len(hex_str) % 2 != 0:
        hex_str = "0" + hex_str
    return bytes.fromhex(hex_str)


def parse_cmd_id(cmd_str: str) -> int:
    """
    Chuyển chuỗi nhập Command ID (Dec hoặc Hex) thành integer 0-255.
    Ví dụ: '0x01' -> 1, '1' -> 1, '1A' -> 26, '0x1A' -> 26.
    """
    s = cmd_str.strip()
    if s.lower().startswith("0x"):
        val = int(s, 16)
    else:
        try:
            val = int(s, 10)
        except ValueError:
            val = int(s, 16)

    if not (0 <= val <= 255):
        raise ValueError(f"Command ID phải từ 0 đến 255 (0x00 - 0xFF), nhận được: {cmd_str}")
    return val


# ============================================================================
# TRANSMISSION LOGIC
# ============================================================================

def send_frame(
    ser: serial.Serial,
    cmd: int,
    data: bytes = b"",
    lock: Optional[threading.Lock] = None,
    label: str = "MANUAL",
) -> bytes:
    """
    Gửi gói tin từ ECU lên Backend qua cổng Serial.
    Hàm này thread-safe nếu truyền vào lock.
    """
    frame = build_frame(cmd, data)
    crc = calc_crc16_ccitt_false(
        cmd.to_bytes(1, 'big') + len(data).to_bytes(2, 'big') + data
    )

    if lock:
        with lock:
            ser.write(frame)
            ser.flush()
    else:
        ser.write(frame)
        ser.flush()

    timestamp = time.strftime("%H:%M:%S")
    print(f"\n{'='*20} [ECU TX LÊN BACKEND - {timestamp} - {label}] {'='*20}")
    print(f"📤 Raw Frame ({len(frame)} bytes): {frame.hex().upper()}")
    print(f"  ├─ 🏷️  Command ID     : {cmd} (Hex: 0x{cmd:02X})")
    print(f"  ├─ 📏 Payload Length : {len(data)} bytes")
    print(f"  ├─ 📦 Payload Raw    : {data.hex().upper() if data else '(Empty)'}")
    if data:
        print(f"  ├─ 🔢 Payload Int    : {int.from_bytes(data, byteorder='big')}")
    print(f"  └─ 🛡️  CRC16 CCITT    : 0x{crc:04X}")
    print(f"[*] Đã truyền gói tin lên Backend thành công!")
    return frame


# ============================================================================
# SIMULATOR CONTROLLER
# ============================================================================

# Nhịp kiểm tra lại khi telemetry đang tắt — đủ ngắn để bật lại thấy tức thì.
IDLE_POLL_S = 0.2


class EcuSimulator:
    """
    Trình quản lý mô phỏng ECU:
    - Thread nhận (RX Worker): Đọc dữ liệu từ backend, validate và phản hồi auto-ack.
    - Thread telemetry (Periodic Worker): Phát dữ liệu cảm biến định kỳ.
    - REPL tương tác: Cho phép người dùng gõ lệnh điều khiển trực tiếp.
    """

    def __init__(
        self,
        port: str,
        baudrate: int,
        auto_ack: bool = False,
        periodic_interval: Optional[float] = None,
    ):
        self.port = port
        self.baudrate = baudrate
        self.auto_ack = auto_ack
        self.periodic_interval = periodic_interval

        self.ser: Optional[serial.Serial] = None
        self.lock = threading.Lock()
        self.stop_event = threading.Event()

        self.rx_count = 0
        self.tx_count = 0

        self.rx_thread: Optional[threading.Thread] = None
        self.periodic_thread: Optional[threading.Thread] = None

        # Dữ liệu mô phỏng cảm biến (thay đổi dần theo thời gian)
        self._sim_rpm = 2500
        self._sim_temp = 85
        self._sim_seq = 0

    def start(self, interactive: bool = True):
        print("=" * 60)
        print("🚗 ECU HARDWARE SIMULATOR (MÔ PHỎNG ECU QUA UART ẢO)")
        print(f"[-] Cổng kết nối : {self.port}")
        print(f"[-] Baudrate     : {self.baudrate}")
        print(f"[-] Auto-ACK     : {'BẬT (Phản hồi tự động)' if self.auto_ack else 'TẮT'}")
        if self.periodic_interval:
            print(f"[-] Periodic TX  : BẬT (Mỗi {self.periodic_interval}s)")
        else:
            print("[-] Periodic TX  : TẮT")
        print("=" * 60)
        print("[*] Đang kết nối tới cổng ảo...")

        try:
            # Dùng timeout=0.2 để loop có thể kiểm tra stop_event và thoát mượt mà
            self.ser = serial.Serial(port=self.port, baudrate=self.baudrate, timeout=0.2)
        except serial.SerialException as e:
            print(f"\n[ERROR]: Không thể mở cổng '{self.port}'.")
            print("[INFO]: Hãy chắc chắn bạn đã chạy lệnh socat để tạo cặp cổng ảo trước!")
            print(f"Chi tiết lỗi: {e}")
            sys.exit(1)

        self.stop_event.clear()

        # 1. Khởi chạy Thread lắng nghe gói tin từ Backend (TX của Backend -> RX của ECU)
        self.rx_thread = threading.Thread(target=self._rx_loop, name="ecu-sim-rx", daemon=True)
        self.rx_thread.start()

        # 2. Khởi chạy Thread phát telemetry định kỳ (nếu cấu hình)
        if self.periodic_interval and self.periodic_interval > 0:
            self.periodic_thread = threading.Thread(target=self._periodic_loop, name="ecu-sim-telemetry", daemon=True)
            self.periodic_thread.start()

        print("[*] ECU Simulator sẵn sàng!")
        if interactive and sys.stdin.isatty():
            self._interactive_prompt()
        else:
            # Chạy nền không có terminal tương tác
            print("[*] Chạy chế độ nền (Daemon). Bấm Ctrl+C để dừng.")
            try:
                while not self.stop_event.is_set():
                    time.sleep(0.5)
            except KeyboardInterrupt:
                print("\n[*] Đang dừng ECU Simulator...")
            finally:
                self.stop()

    def stop(self):
        self.stop_event.set()
        if self.ser and self.ser.is_open:
            try:
                self.ser.close()
            except Exception:
                pass
        print("[*] Đã đóng cổng Serial. Tạm biệt!")

    def _rx_loop(self):
        """Vòng lặp đọc dữ liệu UART từ Backend."""
        while not self.stop_event.is_set():
            if not self.ser or not self.ser.is_open:
                break

            try:
                raw_frame = self.ser.read_until(b'\x00')
            except serial.SerialException:
                break
            except Exception:
                continue

            if not raw_frame:
                continue

            self.rx_count += 1
            timestamp = time.strftime("%H:%M:%S")

            print(f"\n{'='*20} [ECU RX TỪ BACKEND #{self.rx_count} - {timestamp}] {'='*20}")
            print(f"📥 Raw Frame ({len(raw_frame)} bytes): {raw_frame.hex().upper()}")

            try:
                # 1. Giải mã COBS
                decoded = cobs_decode(raw_frame)
                print(f"🔓 COBS Decoded ({len(decoded)} bytes): {decoded.hex().upper()}")

                if len(decoded) < 5:
                    print(f"[ERROR] Kích thước gói tin quá ngắn ({len(decoded)} bytes, tối thiểu 5 bytes).")
                    continue

                cmd_id = decoded[0]
                payload_len = int.from_bytes(decoded[1:3], byteorder='big')
                payload = decoded[3:-2]
                received_crc = int.from_bytes(decoded[-2:], byteorder='big')

                # 2. Kiểm tra CRC16
                data_to_verify = decoded[:-2]
                calculated_crc = calc_crc16_ccitt_false(data_to_verify)
                crc_valid = (received_crc == calculated_crc)

                print(f"  ├─ 🏷️  Command ID     : {cmd_id} (Hex: 0x{cmd_id:02X})")
                print(f"  ├─ 📏 Payload Length : {payload_len} bytes")
                print(f"  ├─ 📦 Payload Raw    : {payload.hex().upper() if payload else '(Empty)'}")
                if payload:
                    print(f"  ├─ 🔢 Payload Int    : {int.from_bytes(payload, byteorder='big')}")

                if crc_valid:
                    print(f"  └─ 🛡️  CRC16 Status   : ✅ HỢP LỆ (0x{received_crc:04X})")
                else:
                    print(f"  └─ 🛡️  CRC16 Status   : ❌ SAI LỆCH! (Nhận: 0x{received_crc:04X} != Tính: 0x{calculated_crc:04X})")

                # 3. Tự động phản hồi ACK nếu được cấu hình
                if crc_valid and self.auto_ack:
                    # Gửi phản hồi: Command ID tương ứng, Payload là mã trạng thái 0x00 (SUCCESS/ACK)
                    ack_payload = b'\x00'
                    self._send(cmd=cmd_id, data=ack_payload, label="AUTO-ACK")
                    print(f"  └─ 🚀 Auto-ACK: Đã gửi phản hồi ACK lên Backend (CMD: 0x{cmd_id:02X}, Status: OK)")

            except Exception as ex:
                print(f"[ERROR] Lỗi xử lý frame nhận: {ex}")

            # In lại prompt sau khi in log nhận
            sys.stdout.write("\necu> ")
            sys.stdout.flush()

    def _periodic_loop(self):
        """Phát telemetry mô phỏng định kỳ."""
        while not self.stop_event.is_set():
            interval = self.periodic_interval

            # Lệnh "periodic off" chỉ xoá chu kỳ; thread vẫn sống và nghỉ ngắn
            # để "periodic <giây>" bật lại được ngay, không cần tạo thread mới.
            if interval is None:
                time.sleep(IDLE_POLL_S)
                continue

            time.sleep(interval)
            if self.stop_event.is_set():
                break

            # Có thể đã bị tắt ngay trong lúc đang ngủ — không phát frame thừa.
            if self.periodic_interval is None:
                continue

            # Tạo payload giả lập: RPM (2 bytes) + Temp (1 byte) + Seq (1 byte)
            self._sim_rpm = (self._sim_rpm + 50) if self._sim_rpm < 4500 else 2000
            self._sim_temp = (self._sim_temp + 1) if self._sim_temp < 98 else 80
            self._sim_seq = (self._sim_seq + 1) % 256

            telemetry_data = bytearray()
            telemetry_data.extend(self._sim_rpm.to_bytes(2, byteorder='big'))
            telemetry_data.extend(self._sim_temp.to_bytes(1, byteorder='big'))
            telemetry_data.extend(self._sim_seq.to_bytes(1, byteorder='big'))

            # CMD 0xAA dành cho Telemetry
            try:
                self._send(cmd=0xAA, data=bytes(telemetry_data), label="PERIODIC-TELEMETRY")
                sys.stdout.write("\necu> ")
                sys.stdout.flush()
            except Exception as ex:
                print(f"[ERROR] Không thể gửi periodic telemetry: {ex}")

    def _send(self, cmd: int, data: bytes = b"", label: str = "MANUAL"):
        """Wrapper gửi có cập nhật biến đếm."""
        send_frame(self.ser, cmd, data, lock=self.lock, label=label)
        self.tx_count += 1

    def _interactive_prompt(self):
        """Giao diện dòng lệnh tương tác (REPL) cho người dùng."""
        print("\n[*] Chế độ tương tác được kích hoạt. Gõ 'help' để xem danh sách lệnh.")
        print("[*] Ví dụ gửi lệnh:  send 0x01 0DAC   (Gửi CMD 0x01 kèm payload 0x0DAC)")
        print("[*] Ví dụ gửi ACK:   ack 0x01         (Gửi ACK cho CMD 0x01)")

        while not self.stop_event.is_set():
            try:
                sys.stdout.write("\necu> ")
                sys.stdout.flush()
                line = sys.stdin.readline()
                if not line:
                    break
                line = line.strip()
                if not line:
                    continue

                parts = line.split()
                cmd = parts[0].lower()

                if cmd in ("exit", "quit", "q"):
                    break

                elif cmd == "help":
                    self._show_help()

                elif cmd == "status":
                    self._show_status()

                elif cmd == "send":
                    if len(parts) < 2:
                        print("[!] Cú pháp: send <cmd_id> [payload_hex]")
                        print("    Ví dụ:  send 0x01 0DAC")
                        print("    Ví dụ:  send 1 3500")
                        continue
                    try:
                        cmd_id = parse_cmd_id(parts[1])
                        payload = parse_hex_payload(" ".join(parts[2:])) if len(parts) > 2 else b""
                        self._send(cmd_id, payload, label="MANUAL-SEND")
                    except Exception as e:
                        print(f"[!] Lỗi khi gửi: {e}")

                elif cmd == "ack":
                    if len(parts) < 2:
                        print("[!] Cú pháp: ack <cmd_id> [status_hex]")
                        print("    Ví dụ:  ack 0x01      (Phản hồi mã trạng thái 0x00 - OK)")
                        print("    Ví dụ:  ack 0x01 01   (Phản hồi mã trạng thái 0x01 - ERROR)")
                        continue
                    try:
                        cmd_id = parse_cmd_id(parts[1])
                        status_byte = parse_hex_payload(parts[2]) if len(parts) > 2 else b'\x00'
                        self._send(cmd_id, status_byte, label="MANUAL-ACK")
                    except Exception as e:
                        print(f"[!] Lỗi khi gửi ACK: {e}")

                elif cmd == "telemetry":
                    # Gửi gói tin đo lường thủ công ngay lập tức
                    rpm = 3200
                    temp = 86
                    payload = rpm.to_bytes(2, 'big') + temp.to_bytes(1, 'big') + b'\x01'
                    self._send(0xAA, payload, label="MANUAL-TELEMETRY")

                elif cmd == "auto-ack":
                    if len(parts) > 1:
                        val = parts[1].lower()
                        if val in ("on", "1", "true"):
                            self.auto_ack = True
                        elif val in ("off", "0", "false"):
                            self.auto_ack = False
                        else:
                            print("[!] Dùng: auto-ack on  hoặc  auto-ack off")
                    print(f"[*] Trạng thái Auto-ACK hiện tại: {'BẬT' if self.auto_ack else 'TẮT'}")

                elif cmd == "periodic":
                    if len(parts) > 1:
                        val = parts[1].lower()
                        if val in ("off", "0", "stop"):
                            self.periodic_interval = None
                            print("[*] Đã tắt chế độ Periodic Telemetry.")
                        else:
                            try:
                                sec = float(val)
                                if sec <= 0:
                                    raise ValueError()
                                self.periodic_interval = sec
                                # Khởi chạy thread nếu chưa có
                                if not self.periodic_thread or not self.periodic_thread.is_alive():
                                    self.periodic_thread = threading.Thread(
                                        target=self._periodic_loop,
                                        name="ecu-sim-telemetry",
                                        daemon=True,
                                    )
                                    self.periodic_thread.start()
                                print(f"[*] Đã bật Periodic Telemetry với chu kỳ {sec} giây.")
                            except ValueError:
                                print("[!] Cú pháp: periodic <giây> hoặc periodic off (Ví dụ: periodic 2.0)")
                    else:
                        print(f"[*] Trạng thái Periodic: {f'{self.periodic_interval}s' if self.periodic_interval else 'TẮT'}")

                else:
                    print(f"[!] Lệnh không xác định: '{cmd}'. Gõ 'help' để xem danh sách lệnh.")

            except KeyboardInterrupt:
                break
            except Exception as ex:
                print(f"[ERROR] Lỗi giao diện: {ex}")

        self.stop()

    def _show_help(self):
        print("""
==================== DANH SÁCH LỆNH TƯƠNG TÁC (ECU SIMULATOR) ====================
  send <cmd_id> [payload_hex]  : Gửi frame tùy chỉnh lên Backend
                                 VD: send 0x01 0DAC
                                 VD: send 0x02 010203
                                 VD: send 0x05 (không payload)
  ack <cmd_id> [status_hex]    : Gửi gói phản hồi ACK (mặc định status=0x00 OK)
                                 VD: ack 0x01
  telemetry                    : Gửi 1 gói tin cảm biến đo lường mẫu (CMD 0xAA)
  auto-ack <on|off>            : Bật / Tắt tự động gửi ACK khi nhận lệnh từ Backend
  periodic <giây|off>          : Bật / Tắt tự động gửi Telemetry định kỳ
                                 VD: periodic 2.0  (mỗi 2 giây gửi 1 gói)
                                 VD: periodic off  (tắt định kỳ)
  status                       : Xem thông tin cổng, số gói RX/TX, cấu hình hiện tại
  help                         : Hiển thị bảng trợ giúp này
  exit / quit                  : Dừng ECU Simulator và thoát
==================================================================================
""")

    def _show_status(self):
        print(f"""
==================== TRẠNG THÁI ECU SIMULATOR ====================
[-] Cổng Serial       : {self.port} @ {self.baudrate} bps
[-] Đã nhận (RX)      : {self.rx_count} gói từ Backend
[-] Đã gửi (TX)       : {self.tx_count} gói lên Backend
[-] Tự động ACK       : {'BẬT' if self.auto_ack else 'TẮT'}
[-] Telemetry định kỳ : {f'BẬT ({self.periodic_interval}s)' if self.periodic_interval else 'TẮT'}
==================================================================
""")


# ============================================================================
# MAIN ENTRYPOINT
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Mô phỏng phần cứng ECU giao tiếp 2 chiều UART với Backend Platform."
    )
    parser.add_argument(
        "--port",
        type=str,
        default="/tmp/ttyV1",
        help="Cổng UART ảo phía ECU (mặc định: /tmp/ttyV1)",
    )
    parser.add_argument(
        "--baudrate",
        type=int,
        default=115200,
        help="Tốc độ Baudrate (mặc định: 115200)",
    )
    parser.add_argument(
        "--auto-ack",
        action="store_true",
        help="Tự động gửi phản hồi ACK khi nhận được gói tin hợp lệ từ Backend",
    )
    parser.add_argument(
        "--periodic",
        type=float,
        default=None,
        help="Phát gói tin Telemetry định kỳ mỗi N giây (ví dụ: --periodic 2.0)",
    )
    parser.add_argument(
        "--no-interactive",
        action="store_true",
        help="Tắt giao diện tương tác dòng lệnh (dành cho chạy nền / daemon)",
    )
    parser.add_argument(
        "--send-cmd",
        type=str,
        default=None,
        help="Gửi 1 lệnh duy nhất lên Backend rồi thoát (One-shot mode, ví dụ: --send-cmd 0x01)",
    )
    parser.add_argument(
        "--payload",
        type=str,
        default="",
        help="Payload hex đi kèm với --send-cmd (ví dụ: --payload '0DAC')",
    )

    args = parser.parse_args()

    # Chế độ One-shot Send
    if args.send_cmd is not None:
        try:
            cmd_id = parse_cmd_id(args.send_cmd)
            payload_data = parse_hex_payload(args.payload)
            print(f"[*] Kết nối tới {args.port} để gửi 1 gói tin...")
            with serial.Serial(port=args.port, baudrate=args.baudrate, timeout=1.0) as ser:
                send_frame(ser, cmd_id, payload_data, label="ONE-SHOT")
            print("[*] Gửi hoàn tất. Thoát.")
            sys.exit(0)
        except Exception as e:
            print(f"[ERROR] Lỗi gửi one-shot: {e}")
            sys.exit(1)

    # Chế độ Simulator đầy đủ
    sim = EcuSimulator(
        port=args.port,
        baudrate=args.baudrate,
        auto_ack=args.auto_ack,
        periodic_interval=args.periodic,
    )
    sim.start(interactive=not args.no_interactive)


if __name__ == "__main__":
    main()