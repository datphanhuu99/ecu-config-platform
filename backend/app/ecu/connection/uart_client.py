import serial
import serial.tools.list_ports
from datetime import datetime
import threading
import logging

logger = logging.getLogger("ecu_backend")

class UartClient:
    def __init__(self):
        self.serial_conn = None
        self.port = None
        self.baudrate = None
        self.error_count = 0
        self.last_updated = datetime.now()
        self._lock = threading.Lock()

    def get_ports(self):
        """Get list of available COM ports"""
        ports = serial.tools.list_ports.comports()
        return [port.device for port in ports]

    def connect(self, port: str, baudrate: int):
        with self._lock:
            if self.serial_conn and self.serial_conn.is_open:
                if self.port == port and self.baudrate == baudrate:
                    return # Already connected to same
                self.serial_conn.close()
            
            try:
                self.serial_conn = serial.Serial(port=port, baudrate=baudrate, timeout=1)
                self.port = port
                self.baudrate = baudrate
                self.last_updated = datetime.now()
                logger.info(f"Connected to {port} at {baudrate} baud.")
            except Exception as e:
                self.error_count += 1
                self.last_updated = datetime.now()
                logger.error(f"Failed to connect to {port}: {e}")
                raise e

    def disconnect(self):
        with self._lock:
            if self.serial_conn and self.serial_conn.is_open:
                self.serial_conn.close()
                logger.info(f"Disconnected from {self.port}.")
            self.serial_conn = None
            self.port = None
            self.baudrate = None
            self.last_updated = datetime.now()

    def get_status(self) -> dict:
        is_connected = self.serial_conn is not None and self.serial_conn.is_open
        return {
            "connected": is_connected,
            "port": self.port,
            "baudrate": self.baudrate,
            "error_count": self.error_count,
            "last_updated": self.last_updated
        }

    def send_frame(self, data: bytes):
        with self._lock:
            if not self.serial_conn or not self.serial_conn.is_open:
                raise Exception("UART port is not connected.")
            try:
                self.serial_conn.write(data)
                self.serial_conn.flush()
                logger.debug(f"Sent {len(data)} bytes: {data.hex().upper()}")
            except Exception as e:
                self.error_count += 1
                self.last_updated = datetime.now()
                logger.error(f"Error sending frame: {e}")
                raise e

    def receive_frame(self):
        """
        Drain one 0x00-terminated frame that the ECU already put on the line.

        Never waits for a reply that may not come: the ACK/NACK protocol is not
        specified yet, so this only surfaces bytes already sitting in the RX
        buffer and returns None when the line is quiet.
        """
        with self._lock:
            if not self.serial_conn or not self.serial_conn.is_open:
                return None
            if self.serial_conn.in_waiting == 0:
                return None
            try:
                frame = self.serial_conn.read_until(b'\x00')
            except Exception as e:
                self.error_count += 1
                self.last_updated = datetime.now()
                logger.error(f"Error reading frame: {e}")
                raise e
            return frame or None


# One UART link per backend process: the port stays open across requests, so
# every caller shares this instance.
uart_manager = UartClient()
