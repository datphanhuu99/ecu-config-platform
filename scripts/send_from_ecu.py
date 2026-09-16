#!/usr/bin/env python3
"""
ECU Standalone Sender CLI
-------------------------
Công cụ dòng lệnh cho phép gửi trực tiếp frame từ ECU lên Backend qua cổng Serial
mà không cần phải khởi chạy giao diện tương tác đầy đủ của simulator.

Rất tiện lợi cho:
- CI / CD kiểm thử tự động
- Viết shell script kiểm thử luồng RX của Backend
- Gửi nhanh một gói tin với chu kỳ lặp lại tùy chỉnh

Ví dụ:
  python3 scripts/send_from_ecu.py --cmd 0x01 --payload 0DAC
  python3 scripts/send_from_ecu.py --cmd 0x02 --payload "01 02 03" --repeat 5 --interval 0.5
"""

import sys
import time
import argparse
import serial

try:
    from ecu_simulator import build_frame, parse_cmd_id, parse_hex_payload, send_frame
except ImportError:
    # Nếu chạy từ thư mục khác
    from scripts.ecu_simulator import build_frame, parse_cmd_id, parse_hex_payload, send_frame


def main():
    parser = argparse.ArgumentParser(
        description="Gửi gói tin từ ECU lên Backend Platform qua cổng UART ảo."
    )
    parser.add_argument(
        "--port",
        type=str,
        default="/tmp/ttyV1",
        help="Cổng Serial phía ECU (mặc định: /tmp/ttyV1)",
    )
    parser.add_argument(
        "--baudrate",
        type=int,
        default=115200,
        help="Tốc độ Baudrate (mặc định: 115200)",
    )
    parser.add_argument(
        "--cmd",
        type=str,
        required=True,
        help="Command ID cần gửi (Dec hoặc Hex, ví dụ: 0x01 hoặc 1)",
    )
    parser.add_argument(
        "--payload",
        type=str,
        default="",
        help="Chuỗi dữ liệu hex của Payload (ví dụ: '0DAC' hoặc '01 02 03')",
    )
    parser.add_argument(
        "--repeat",
        type=int,
        default=1,
        help="Số lần gửi gói tin (mặc định: 1)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=1.0,
        help="Khoảng thời gian nghỉ giữa các lần gửi nếu repeat > 1 (giây, mặc định: 1.0)",
    )

    args = parser.parse_args()

    try:
        cmd_id = parse_cmd_id(args.cmd)
        payload_bytes = parse_hex_payload(args.payload)
    except Exception as err:
        print(f"[ERROR] Tham số không hợp lệ: {err}")
        sys.exit(1)

    print("=" * 60)
    print("📤 ECU STANDALONE SENDER")
    print(f"[-] Cổng kết nối : {args.port} @ {args.baudrate} bps")
    print(f"[-] Command ID   : {cmd_id} (Hex: 0x{cmd_id:02X})")
    print(f"[-] Payload      : {payload_bytes.hex().upper() if payload_bytes else '(Empty)'} ({len(payload_bytes)} bytes)")
    print(f"[-] Số lần gửi   : {args.repeat}")
    print("=" * 60)

    try:
        ser = serial.Serial(port=args.port, baudrate=args.baudrate, timeout=1.0)
    except serial.SerialException as e:
        print(f"[ERROR] Không thể mở cổng '{args.port}': {e}")
        print("[INFO] Hãy kiểm tra xem socat đã chạy hay cổng có đang bị chiếm bởi tiến trình khác không.")
        sys.exit(1)

    with ser:
        for i in range(1, args.repeat + 1):
            label = f"REPEAT {i}/{args.repeat}" if args.repeat > 1 else "SINGLE"
            send_frame(ser, cmd=cmd_id, data=payload_bytes, label=label)
            if i < args.repeat:
                time.sleep(args.interval)

    print("\n[OK] Hoàn tất quá trình truyền.")


if __name__ == "__main__":
    main()
