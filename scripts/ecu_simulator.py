#!/usr/bin/env python3
"""
ECU Hardware Simulator (Virtual UART Receiver)
---------------------------------------------
Script này đóng vai trò như một mạch ECU ảo, kết nối vào cổng Serial ảo (PTY)
để nhận gói tin từ Backend, giải mã COBS và kiểm tra tính toàn vẹn dữ liệu (CRC16).

Sử dụng kết hợp với `socat` trên Linux / WSL.
"""

import sys
import time
import argparse
import serial

def cobs_decode(data: bytes) -> bytes:
    """
    Giải mã COBS (Consistent Overhead Byte Stuffing).
    Loại bỏ byte phân tách frame 0x00 ở cuối trước khi decode.
    """
    data = data.rstrip(b'\x00')
    decoded = bytearray()
    idx = 0
    length = len(data)
    
    while idx < length:
        code = data[idx]
        if code == 0:
            break
        idx += 1
        for _ in range(code - 1):
            if idx < length:
                decoded.append(data[idx])
                idx += 1
        if code < 0xFF and idx < length:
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

def run_simulator(port: str, baudrate: int):
    print("=" * 60)
    print("ECU HARDWARE SIMULATOR (Mo phong ECU qua UART ao)")
    print(f"[-] Port     : {port}")
    print(f"[-] Baudrate : {baudrate}")
    print("=" * 60)
    print("[*] Dang cho ket noi tu Backend / Web Platform...")

    try:
        ser = serial.Serial(port=port, baudrate=baudrate, timeout=None)
    except serial.SerialException as e:
        print(f"\n[ERROR]: Khong the mo cong '{port}'.")
        print("[INFO]: Hay chac chan ban da chay lenh socat de tao cap cong ao truoc!")
        print(f"Chi tiet loi: {e}")
        sys.exit(1)

    with ser:
        packet_count = 0
        try:
            while True:
                # Đọc luồng byte cho đến khi gặp byte kết thúc 0x00 (COBS delimiter)
                raw_frame = ser.read_until(b'\x00')
                if not raw_frame:
                    continue

                packet_count += 1
                timestamp = time.strftime("%H:%M:%S")

                print(f"\n{'='*20} [GOI TIN #{packet_count} - {timestamp}] {'='*20}")
                print(f"[+] Raw Frame ({len(raw_frame)} bytes): {raw_frame.hex().upper()}")

                try:
                    # 1. Giải mã COBS
                    decoded = cobs_decode(raw_frame)
                    print(f"[+] COBS Decoded ({len(decoded)} bytes): {decoded.hex().upper()}")

                    # Frame tối thiểu gồm: CMD(1 byte) + Length(2 bytes) + CRC(2 bytes) = 5 bytes
                    if len(decoded) < 5:
                        print(f"[ERROR] Kich thuoc goi tin qua ngan ({len(decoded)} bytes).")
                        continue

                    cmd_id = decoded[0]
                    payload_len = int.from_bytes(decoded[1:3], byteorder='big')
                    payload = decoded[3:-2]
                    received_crc = int.from_bytes(decoded[-2:], byteorder='big')

                    # 2. Kiểm tra CRC16
                    data_to_verify = decoded[:-2]
                    calculated_crc = calc_crc16_ccitt_false(data_to_verify)
                    crc_valid = (received_crc == calculated_crc)

                    # 3. Hiển thị thông số chi tiết
                    print(f"  |- Command ID     : {cmd_id} (Hex: 0x{cmd_id:02X})")
                    print(f"  |- Payload Length : {payload_len} bytes")
                    print(f"  |- Payload Raw    : {payload.hex().upper() if payload else '(Empty)'}")
                    if payload:
                        print(f"  |- Payload Int    : {int.from_bytes(payload, byteorder='big')}")
                    
                    if crc_valid:
                        print(f"  |- CRC16 Status   : [OK] HOP LE (0x{received_crc:04X})")
                    else:
                        print(f"  |- CRC16 Status   : [ERROR] SAI LECH! (Nhan: 0x{received_crc:04X} != Tinh: 0x{calculated_crc:04X})")

                except Exception as ex:
                    print(f"[ERROR] Loi xu ly frame: {ex}")

        except KeyboardInterrupt:
            print("\n[*] Dung ECU Simulator. Tam biet!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Mo phong ECU nhan lenh UART ao.")
    parser.add_argument("--port", type=str, default="/tmp/ttyV1", help="Cong UART ao phia ECU (mac dinh: /tmp/ttyV1)")
    parser.add_argument("--baudrate", type=int, default=115200, help="Toc do Baudrate (mac dinh: 115200)")
    args = parser.parse_args()

    run_simulator(port=args.port, baudrate=args.baudrate)