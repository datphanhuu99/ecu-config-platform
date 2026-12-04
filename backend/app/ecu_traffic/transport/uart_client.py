import logging
import queue
import threading
from datetime import datetime, timezone
from typing import Callable, Optional

import serial
import serial.tools.list_ports

from app.core.config import settings
from app.ecu_traffic.streaming.log_buffer import LogBuffer, log_buffer
from app.core.exceptions import (
    UartConnectError,
    UartError,
    UartNotConnectedError,
    UartWriteError,
)
from app.ecu_traffic.dispatcher.rx_dispatcher import RxDispatcher
from app.ecu_traffic.transport.uart_receiver import UartReceiver

logger = logging.getLogger(__name__)

class UartClient:
    def __init__(
        self,
        rx_queue_maxsize: int = settings.rx_queue_maxsize,
        buffer: Optional[LogBuffer] = None,
    ):
        self.serial_conn = None
        self.port = None
        self.baudrate = None
        self.error_count = 0
        self.last_updated = datetime.now(timezone.utc)
        # Only guards writes and connect/disconnect; UartReceiver owns reads
        # independently so TX is never blocked by a slow RX byte.
        self._writer_lock = threading.Lock()
        # Bounded so a chatty ECU cannot balloon memory; drops are surfaced by UartReceiver.
        self._rx_queue: "queue.Queue[bytes]" = queue.Queue(maxsize=rx_queue_maxsize)
        self._log_buffer = buffer if buffer is not None else log_buffer
        self._uart_receiver = UartReceiver(self._rx_queue)
        self._rx_dispatcher = RxDispatcher(self._rx_queue, self._log_buffer)

    def set_on_disconnect(self, callback: Optional[Callable[[], None]]) -> None:
        """Register a callback fired when the serial link drops unexpectedly."""
        if callback is None:
            self._uart_receiver.set_on_error(None)
        else:
            self._uart_receiver.set_on_error(lambda _exc: callback())

    def get_ports(self):
        """Get list of available COM ports"""
        try:
            return [port.device for port in serial.tools.list_ports.comports()]
        except (serial.SerialException, OSError) as e:
            raise UartError(f"Failed to list serial ports: {e}") from e

    def connect(self, port: str, baudrate: int):
        # LOCKING INVARIANT: We hold _writer_lock while stopping the RX pipeline.
        # This is currently safe because neither the UartReceiver nor RxDispatcher thread
        # attempts to acquire _writer_lock. If future logic requires the background
        # threads to write to the port (and thus acquire the lock), this MUST be
        # refactored to stop the pipeline outside the lock to avoid deadlocks.
        with self._writer_lock:
            if self.serial_conn and self.serial_conn.is_open:
                if self.port == port and self.baudrate == baudrate:
                    return
                self._stop_rx_pipeline()
                self.serial_conn.close()

            try:
                self.serial_conn = serial.Serial(port=port, baudrate=baudrate, timeout=1)
                self.serial_conn.reset_input_buffer()
                self.port = port
                self.baudrate = baudrate
                self.last_updated = datetime.now(timezone.utc)
                logger.info("Connected to %s at %d baud.", port, baudrate)
            except (serial.SerialException, OSError, ValueError) as e:
                self.error_count += 1
                self.last_updated = datetime.now(timezone.utc)
                logger.exception("Failed to connect to %s", port)
                raise UartConnectError(str(e)) from e

            self._start_rx_pipeline()

    def disconnect(self):
        # LOCKING INVARIANT: We hold _writer_lock while stopping the RX pipeline.
        # See comment in connect() regarding thread safety and deadlock avoidance.
        with self._writer_lock:
            self._stop_rx_pipeline()
            if self.serial_conn and self.serial_conn.is_open:
                self.serial_conn.close()
                logger.info("Disconnected from %s.", self.port)
            self.serial_conn = None
            self.port = None
            self.baudrate = None
            self.last_updated = datetime.now(timezone.utc)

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
        with self._writer_lock:
            if not self.serial_conn or not self.serial_conn.is_open:
                raise UartNotConnectedError("UART port is not connected.")
            try:
                self.serial_conn.write(data)
                self.serial_conn.flush()
                logger.debug("Sent %d bytes: %s", len(data), data.hex().upper())
            except (serial.SerialException, OSError) as e:
                self.error_count += 1
                self.last_updated = datetime.now(timezone.utc)
                logger.exception("Error sending frame")
                raise UartWriteError(str(e)) from e

    def _start_rx_pipeline(self) -> None:
        self._rx_dispatcher.set_port(self.port)
        self._rx_dispatcher.start()
        self._uart_receiver.start(self.serial_conn)

    def _stop_rx_pipeline(self) -> None:
        # Reader first so no new frames land in the queue while dispatcher drains.
        self._uart_receiver.stop()
        self._rx_dispatcher.stop()
        # Drop leftover frames so a reconnect starts on a clean queue.
        while True:
            try:
                self._rx_queue.get_nowait()
            except queue.Empty:
                break


# One UART link per backend process: the port stays open across requests, so
# every caller shares this instance.
uart_manager = UartClient()
