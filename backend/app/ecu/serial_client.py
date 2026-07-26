import os
import logging
import struct
import time

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("UartClient")

try:
    import serial
except ImportError:
    serial = None

from app.ecu.protocol import (
    CMD_GET_STATUS,
    CMD_NACK,
    CMD_STATUS_RESP,
    ProtocolError,
    build_custom_frame,
    build_frame,
    parse_custom_frame,
    parse_frame,
)


def list_available_ports() -> list:
    """Lists available serial ports or returns fallback mock list if empty"""
    try:
        import serial.tools.list_ports
        ports = serial.tools.list_ports.comports()
        devices = [port.device for port in ports]
        # Always include MOCK_PORT and ensure fallback list has mock items
        if "MOCK_PORT" not in devices:
            devices.append("MOCK_PORT")
        if len(devices) <= 1: # Only MOCK_PORT was appended
            devices = ["COM3", "COM4", "/dev/ttyUSB0", "MOCK_PORT"]
        return devices
    except Exception:
        return ["COM3", "COM4", "/dev/ttyUSB0", "MOCK_PORT"]

class UartClient:
    def __init__(self):
        self.mock_mode = os.getenv("MOCK_SERIAL", "true").lower() == "true"
        self.port = os.getenv("SERIAL_PORT", "COM3")
        self.baudrate = 115200
        self.timeout = 2.0  # 2 seconds timeout
        self.ser = None

        # Mock ECU state
        self.mock_node_id = 1
        self.mock_uart_baudrate = 115200
        self.mock_tx_interval = 100
        self.mock_operating_mode = 1
        self.mock_error_count = 0
        
        # Simulate errors or latency
        self.mock_timeout_simulation = False
        self.mock_checksum_error_simulation = False
        self.mock_nack_simulation = False

    def connect(self):
        if self.mock_mode:
            logger.info("UartClient initialized in MOCK mode")
            return True
        
        if not serial:
            logger.error("pyserial library not found. Falling back to MOCK mode.")
            self.mock_mode = True
            return True

        try:
            logger.info(f"Connecting to physical Serial Port: {self.port} at {self.baudrate} baud...")
            self.ser = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=self.timeout
            )
            return self.ser.is_open
        except Exception as e:
            logger.error(f"Failed to open Serial Port {self.port}: {e!s}. Falling back to MOCK mode.")
            self.mock_mode = True
            return True

    def disconnect(self):
        if self.ser and self.ser.is_open:
            self.ser.close()
            logger.info("Serial Port closed.")

    def send_and_receive(self, command: int, payload: bytes = b"") -> tuple[int, bytes]:
        """
        Sends a frame and waits for the response from the ECU.
        Returns (response_command, response_payload).
        Raises ProtocolError or TimeoutError.
        """
        frame_to_send = build_frame(command, payload)
        
        if self.mock_mode:
            return self._handle_mock_communication(command, payload, frame_to_send)
        
        # Physical Serial communication
        if not self.ser or not self.ser.is_open:
            if not self.connect():
                raise ProtocolError("ECU_NOT_CONNECTED", "Serial port is not open and connection failed.")
        
        try:
            # Clear input/output buffers
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
            
            logger.info(f"TX UART Frame: {frame_to_send.hex().upper()}")
            self.ser.write(frame_to_send)

            # Read response
            # Wait for header: 2 bytes (0xAA 0x55)
            header_bytes = self.ser.read(2)
            if len(header_bytes) < 2:
                raise ProtocolError("UART_TIMEOUT", "ECU did not respond (timeout waiting for header)")

            if header_bytes != b'\xAA\x55':
                # Attempt to resynchronize or fail
                raise ProtocolError("VALIDATION_ERROR", f"Invalid response header received: {header_bytes.hex()}")
            
            # Read Length byte
            length_byte = self.ser.read(1)
            if len(length_byte) < 1:
                raise ProtocolError("UART_TIMEOUT", "Timeout waiting for length byte")
            
            length = length_byte[0]
            
            # Read remaining bytes: Command (1B) + Payload (length-1) + Checksum (1B)
            # Total to read: length + 1
            remaining = self.ser.read(length + 1)
            if len(remaining) < (length + 1):
                raise ProtocolError("UART_TIMEOUT", f"Timeout waiting for frame body. Read {len(remaining)} of {length + 1} bytes.")
            
            full_response = header_bytes + length_byte + remaining
            logger.info(f"RX UART Frame: {full_response.hex().upper()}")
            
            # Parse the response frame
            resp_cmd, resp_payload = parse_frame(full_response)
            return resp_cmd, resp_payload

        except ProtocolError:
            raise
        except Exception as e:
            logger.error(f"Serial communications error: {e!s}")
            raise ProtocolError("INTERNAL_ERROR", f"Serial communications failed: {e!s}")

    def _handle_mock_communication(self, command: int, payload: bytes, frame_to_send: bytes) -> tuple[int, bytes]:
        """
        Simulates the behavior of the ECU over UART.
        """
        logger.info(f"TX Mock UART Frame: {frame_to_send.hex().upper()}")

        # Simulate network delay/processing latency (50-150ms)
        time.sleep(0.1)

        # 1. Simulate Timeout
        if self.mock_timeout_simulation:
            logger.warning("Simulating UART Timeout...")
            time.sleep(self.timeout + 0.5)
            raise ProtocolError("UART_TIMEOUT", f"ECU failed to respond within {self.timeout}s (simulated)")

        # 2. Checksum check simulation
        # In a real system, the ECU validates the host's checksum. We validate it here too:
        try:
            parse_frame(frame_to_send)
        except ProtocolError as pe:
            logger.error(f"Host sent invalid frame structure to mock: {pe.message}")
            return CMD_NACK, bytes([0x01])  # 0x01: Checksum error code

        if command == CMD_GET_STATUS:
            # Build mock status response payload (5 bytes):
            # 0: Connection status (1 = connected)
            # 1: Mode (operating_mode)
            # 2-3: Error counter (2 bytes, big-endian)
            # 4: Reserved
            resp_payload = struct.pack(
                '>BBHB',
                1, # Connected
                self.mock_operating_mode,
                self.mock_error_count,
                0x00 # Reserved
            )
            return CMD_STATUS_RESP, resp_payload

        else:
            # Unknown command
            return CMD_NACK, bytes([0x08])  # 0x08: Unsupported command

    def send_and_receive_custom(self, cmd: int, data: bytes) -> tuple[int, bytes]:
        """
        Sends a custom frame: CMD (1B) + LEN (2B) + DATA (nB) + CRC (2B)
        and waits for a response from the ECU using the same structure.
        Returns (response_command, response_payload).
        """
        frame_to_send = build_custom_frame(cmd, data)
        
        if self.mock_mode:
            return self._handle_mock_custom_communication(cmd, data, frame_to_send)
        
        # Physical Serial communication
        if not self.ser or not self.ser.is_open:
            if not self.connect():
                raise ProtocolError("ECU_NOT_CONNECTED", "Serial port is not open and connection failed.")
                
        try:
            # Clear input/output buffers
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
            
            logger.info(f"TX UART Custom Frame: {frame_to_send.hex().upper()}")
            self.ser.write(frame_to_send)
            
            # Read response
            # Read CMD (1B) + LEN (2B)
            header_bytes = self.ser.read(3)
            if len(header_bytes) < 3:
                raise ProtocolError("UART_TIMEOUT", "ECU did not respond (timeout waiting for custom frame header)")
            
            resp_cmd, length = struct.unpack('>B H', header_bytes)
            
            # Read DATA (length B) + CRC (2B)
            remaining_to_read = length + 2
            remaining_bytes = self.ser.read(remaining_to_read)
            if len(remaining_bytes) < remaining_to_read:
                raise ProtocolError("UART_TIMEOUT", f"Timeout waiting for custom frame body. Read {len(remaining_bytes)} of {remaining_to_read} bytes.")
            
            full_response = header_bytes + remaining_bytes
            logger.info(f"RX UART Custom Frame: {full_response.hex().upper()}")
            
            # Parse and validate CRC
            resp_cmd, resp_payload = parse_custom_frame(full_response)
            return resp_cmd, resp_payload
            
        except ProtocolError:
            raise
        except Exception as e:
            logger.error(f"Serial communications error: {e!s}")
            raise ProtocolError("INTERNAL_ERROR", f"Serial communications failed: {e!s}")

    def _handle_mock_custom_communication(self, cmd: int, data: bytes, frame_to_send: bytes) -> tuple[int, bytes]:
        """
        Simulates the ECU response for a custom command structure.
        """
        logger.info(f"TX Mock UART Custom Frame: {frame_to_send.hex().upper()}")
        time.sleep(0.1) # Simulate transmission delay
        
        # 1. Simulate Timeout
        if self.mock_timeout_simulation:
            logger.warning("Simulating UART Timeout...")
            time.sleep(self.timeout + 0.5)
            raise ProtocolError("UART_TIMEOUT", f"ECU failed to respond within {self.timeout}s (simulated)")
            
        # 2. Validate the host's frame CRC
        try:
            parse_custom_frame(frame_to_send)
        except ProtocolError as pe:
            logger.error(f"Host sent invalid custom frame to mock: {pe.message}")
            return 0x82, bytes([0x01]) # NACK (0x82) with Checksum error code (0x01)
            
        # 3. Simulate ECU processing of different command types
        if self.mock_nack_simulation:
            logger.warning("Simulating ECU NACK response...")
            return 0x82, bytes([0x02]) # Parameter rejection
            
        # Response CMD = CMD | 0x80 (standard response mapping)
        resp_cmd = (cmd | 0x80) & 0xFF
        
        # Create a mock response payload:
        # Echo back "ACK: " + original data
        resp_payload = b"ACK: " + data if data else b"ACK"
        
        return resp_cmd, resp_payload


# Singleton client instance
uart_client = UartClient()
