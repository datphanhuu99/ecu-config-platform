import struct

# Header constants
HEADER = b'\xAA\x55'

# Command IDs
CMD_GET_STATUS = 0x03

# Response/Notification Command IDs (ECU -> Host)
CMD_ACK = 0x81
CMD_NACK = 0x82
CMD_STATUS_RESP = 0x83

class ProtocolError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(self.message)

def calculate_checksum(data: bytes) -> int:
    """Calculates checksum (sum of bytes modulo 256)"""
    return sum(data) % 256

def build_frame(command: int, payload: bytes = b'') -> bytes:
    """Builds a full UART Frame with header, length, command, payload, and checksum"""
    length = 1 + len(payload)  # 1 byte for command + payload length
    frame_body = bytes([length, command]) + payload
    checksum = calculate_checksum(frame_body)
    return HEADER + frame_body + bytes([checksum])


def parse_frame(frame: bytes) -> tuple[int, bytes]:
    """Parses a full UART Frame and validates checksum"""
    if len(frame) < 5:
        raise ProtocolError("VALIDATION_ERROR", f"Frame too short ({len(frame)} bytes)")

    if frame[0:2] != HEADER:
        raise ProtocolError("VALIDATION_ERROR", f"Invalid frame header: {frame[0:2].hex()}")

    length = frame[2]
    # Total expected frame length: SOF (2) + Length (1) + Command (1) + Payload (length-1) + Checksum (1)
    # Total = 3 + length + 1
    total_length = 3 + length + 1
    if len(frame) < total_length:
        raise ProtocolError("VALIDATION_ERROR", f"Incomplete frame. Expected {total_length} bytes, got {len(frame)}")

    expected_checksum = frame[3+length]
    checksum_body = frame[2:3+length]  # Includes Length, Command, and Payload
    calculated_checksum = calculate_checksum(checksum_body)

    if calculated_checksum != expected_checksum:
        raise ProtocolError("CHECKSUM_ERROR", f"Checksum mismatch: calculated {calculated_checksum}, expected {expected_checksum}")

    command = frame[3]
    payload = frame[4:3+length]

    return command, payload


def calculate_crc16(data: bytes) -> int:
    """Calculates Modbus CRC-16 (polynomial 0x8005, initial 0xFFFF, reflected)"""
    crc = 0xFFFF
    for pos in data:
        crc ^= pos
        for _ in range(8):
            if (crc & 1) != 0:
                crc >>= 1
                crc ^= 0xA001
            else:
                crc >>= 1
    return crc

def build_custom_frame(cmd: int, data: bytes) -> bytes:
    """
    Builds a custom frame: CMD (1B) + LEN (2B, Big-Endian) + DATA (nB) + CRC (2B, Big-Endian)
    CRC is calculated over: [CMD] + [LEN] + [DATA]
    """
    header = struct.pack('>B H', cmd, len(data))
    payload = header + data
    crc = calculate_crc16(payload)
    return payload + struct.pack('>H', crc)

def parse_custom_frame(frame: bytes) -> tuple[int, bytes]:
    """
    Parses custom frame: CMD (1B) + LEN (2B, Big-Endian) + DATA (nB) + CRC (2B, Big-Endian)
    Validates CRC and length.
    Returns (cmd, data).
    """
    if len(frame) < 5:
        raise ProtocolError("VALIDATION_ERROR", f"Custom frame too short ({len(frame)} bytes)")
    
    cmd, length = struct.unpack('>B H', frame[0:3])
    total_length = 3 + length + 2
    if len(frame) < total_length:
        raise ProtocolError("VALIDATION_ERROR", f"Incomplete custom frame. Expected {total_length} bytes, got {len(frame)}")
    
    data = frame[3:3+length]
    expected_crc, = struct.unpack('>H', frame[3+length:3+length+2])
    
    calculated_crc = calculate_crc16(frame[0:3+length])
    if calculated_crc != expected_crc:
        raise ProtocolError("CHECKSUM_ERROR", f"CRC16 mismatch: calculated 0x{calculated_crc:04X}, expected 0x{expected_crc:04X}")
    
    return cmd, data

