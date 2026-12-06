import serial
import logging
import os
from datetime import datetime

logger = logging.getLogger(__name__)


class SerialManager:
    """
    Manages serial port operations and communications.
    Handles establishing connections, disconnection, transmission,
    reception, and logging of hexadecimal and ASCII operations to log files.
    """
    def __init__(self, port=None, baudrate=115200, rtscts=False, log_dir="logs", write_timeout=0.5):
        """
        Initialize SerialManager settings.
        
        Args:
            port: String name of the serial port (e.g. /dev/ttyUSB0).
            baudrate: Port baudrate speed (default 115200).
            rtscts: Enable hardware RTS/CTS flow control.
            log_dir: Directory to save connection log output.
            write_timeout: Maximum seconds to wait for a serial write.
        """
        self.ser = None
        self.port = port
        self.baudrate = baudrate
        self.rtscts = rtscts
        self.log_dir = log_dir
        self.write_timeout = write_timeout
        self.is_connected = False
        
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
            
        self.log_file = os.path.join(log_dir, f"uart_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
 
    def connect(self):
        """
        Open the configured serial interface and verify connectivity.
        
        Returns:
            A tuple of (success_boolean, status_message_string).
        """
        try:
            self.ser = serial.Serial(
                self.port,
                self.baudrate,
                rtscts=self.rtscts,
                timeout=0.1,
                write_timeout=self.write_timeout,
                # Lock the device so a second tool instance fails to open it
                # instead of silently splitting the RX bytes with this one.
                exclusive=True,
            )
            self.is_connected = True
            try:
                self.log(f"[STATUS] Connected to {self.port} at {self.baudrate} baud (RTS/CTS: {self.rtscts})")
            except OSError as exc:
                logger.warning("Connected to %s but could not write the connection log: %s", self.port, exc)
            return True, "Connected"
        except Exception as e:
            self.is_connected = False
            if self.ser and getattr(self.ser, "is_open", False):
                try:
                    self.ser.close()
                except Exception:
                    pass
            return False, str(e)

    def disconnect(self):
        """
        Safely disconnect from the active serial interface.
        """
        close_error = None
        try:
            if self.ser and getattr(self.ser, "is_open", False):
                self.ser.close()
        except Exception as exc:
            close_error = exc
        finally:
            self.is_connected = False

        try:
            self.log("[STATUS] Disconnected")
        except OSError as exc:
            logger.warning("Could not write the disconnection log: %s", exc)

        if close_error:
            return False, f"Failed to close serial port: {close_error}"
        return True, "Disconnected"

    def send_raw(self, data: bytes):
        """
        Transmit raw byte strings over the open serial port.
        
        Args:
            data: Raw byte content to transmit.
        """
        if not self.is_connected or not self.ser or not getattr(self.ser, "is_open", True):
            return False, "Serial port is not connected"

        try:
            written = self.ser.write(data)
        except serial.SerialTimeoutException as exc:
            return False, f"Serial write timed out: {exc}"
        except Exception as exc:
            return False, f"Serial write failed: {exc}"

        if written != len(data):
            return False, f"Serial write incomplete: wrote {written} of {len(data)} bytes"

        try:
            self.log_hex("[TX]", data)
        except OSError as exc:
            logger.warning("Sent %d byte(s) but could not write the TX log: %s", written, exc)
        return True, f"Sent {written} byte(s)"

    def read(self, size=1024):
        """
        Read up to 'size' bytes from the serial buffer.
        
        Args:
            size: Maximum quantity of bytes to extract.
            
        Returns:
            Raw bytes extracted from the device buffer.
        """
        if self.is_connected and self.ser:
            return self.ser.read(size)
        return b""

    def log(self, message):
        """
        Write timestamped text logs to the log file.
        
        Args:
            message: Text trace string.
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        log_entry = f"[{timestamp}] {message}\n"
        with open(self.log_file, "a") as f:
            f.write(log_entry)

    def log_hex(self, tag, data: bytes):
        """
        Log hex representations of transmitted/received bytes.
        
        Args:
            tag: Logging tag prefix (e.g. '[RX]', '[TX]').
            data: Target byte sequence.
        """
        hex_str = ' '.join([f'{b:02X}' for b in data])
        self.log(f"{tag} {hex_str}")
