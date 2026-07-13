import threading

class RXWorker(threading.Thread):
    """
    Worker thread that continuously reads raw bytes from the SerialManager,
    passes them to the FrameCodec to reconstruct complete messages, and
    triggers callbacks upon raw data reception and successful frame decoding.
    """
    def __init__(self, serial_manager, codec, on_message_received=None, on_raw_received=None):
        """
        Initialize the RX worker thread.
        
        Args:
            serial_manager: SerialManager instance to read bytes from.
            codec: FrameCodec instance used for packet extraction.
            on_message_received: Callback function invoked when a message is successfully unpacked.
            on_raw_received: Callback function invoked for raw bytes.
        """
        super().__init__()
        self.serial_manager = serial_manager
        self.codec = codec
        self.on_message_received = on_message_received
        self.on_raw_received = on_raw_received
        self._stop_event = threading.Event()
        self.paused = False
        self.daemon = True

    @property
    def running(self):
        """Return whether the worker is still accepting receive work."""
        return not self._stop_event.is_set()

    def run(self):
        """
        Main runner loop of the background thread that queries SerialManager for bytes
        and processes the received stream.
        """
        while not self._stop_event.is_set():
            if self.serial_manager.is_connected and not self.paused:
                try:
                    data = self.serial_manager.read(128)
                    if self._stop_event.is_set():
                        break
                    if data:
                        # Log raw RX
                        self.serial_manager.log_hex("[RX]", data)
                        
                        # Try to unpack frames
                        messages = self.codec.unpack(data)
                        for msg_id, payload in messages:
                            if self.on_message_received:
                                self.on_message_received(msg_id, payload)
                        
                        # Also pass raw data for terminal display if needed
                        if self.on_raw_received:
                            self.on_raw_received(data)
                    else:
                        self._stop_event.wait(0.01)
                except Exception as e:
                    if self._stop_event.is_set():
                        break
                    self.serial_manager.log(f"[ERROR] RX Worker error: {e}")
                    self._stop_event.wait(1)
            else:
                self._stop_event.wait(0.1)

    def stop(self):
        """
        Stop the worker thread run execution loop.
        """
        self._stop_event.set()
