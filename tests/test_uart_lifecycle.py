import os
import serial
import tempfile
import threading
import unittest
from unittest.mock import patch

import yaml

from uart.cobs import cobs_decode
from uart.controller import UARTController
from uart.serial_manager import SerialManager


class FakePort:
    def __init__(self, write_result=None, write_error=None):
        self.is_open = True
        self.write_result = write_result
        self.write_error = write_error
        self.closed = False

    def write(self, data):
        if self.write_error:
            raise self.write_error
        return len(data) if self.write_result is None else self.write_result

    def close(self):
        self.closed = True
        self.is_open = False


class FakeSerialManager:
    def __init__(self):
        self.is_connected = False
        self.port = "FAKE"
        self.send_result = (True, "Sent")
        self.sent_data = []
        self.connect_count = 0
        self.disconnect_count = 0
        self.read_entered = threading.Event()
        self._read_release = threading.Event()

    def connect(self):
        self.connect_count += 1
        self.is_connected = True
        self.read_entered = threading.Event()
        self._read_release = threading.Event()
        return True, "Connected"

    def disconnect(self):
        self.disconnect_count += 1
        self.is_connected = False
        self._read_release.set()
        return True, "Disconnected"

    def send_raw(self, data):
        self.sent_data.append(data)
        return self.send_result

    def read(self, _size):
        release = self._read_release
        self.read_entered.set()
        release.wait(1)
        return b""

    def log(self, _message):
        pass

    def log_hex(self, _tag, _data):
        pass


class NonReleasingSerialManager(FakeSerialManager):
    def disconnect(self):
        self.disconnect_count += 1
        self.is_connected = False
        return True, "Disconnected"


def make_controller(formats_dir):
    for filename, content in (
        ("maps.yaml", {}),
        (
            "commands.yaml",
            [{"name": "PING", "msg_id": 1, "direction": "tx", "payload": []}],
        ),
        ("rx_messages.yaml", []),
    ):
        with open(os.path.join(formats_dir, filename), "w") as file:
            yaml.safe_dump(content, file)
    return UARTController(formats_dir=formats_dir)


class TestSerialManager(unittest.TestCase):
    def test_connect_configures_bounded_write_timeout(self):
        with tempfile.TemporaryDirectory() as log_dir:
            manager = SerialManager("FAKE", log_dir=log_dir)
            fake_port = FakePort()

            with patch("uart.serial_manager.serial.Serial", return_value=fake_port) as serial_ctor:
                success, _message = manager.connect()

            self.assertTrue(success)
            serial_ctor.assert_called_once_with(
                "FAKE",
                115200,
                rtscts=False,
                timeout=0.1,
                write_timeout=0.5,
                exclusive=True,
            )

    def test_second_instance_cannot_open_locked_port(self):
        master_fd, slave_fd = os.openpty()
        port = os.ttyname(slave_fd)
        with tempfile.TemporaryDirectory() as log_dir:
            first = SerialManager(port, log_dir=log_dir)
            second = SerialManager(port, log_dir=log_dir)
            try:
                self.assertTrue(first.connect()[0])
                success, message = second.connect()
                self.assertFalse(success)
                self.assertIn("lock", message.lower())
            finally:
                first.disconnect()
                os.close(slave_fd)
                os.close(master_fd)

    def test_send_raw_rejects_disconnected_transport(self):
        with tempfile.TemporaryDirectory() as log_dir:
            manager = SerialManager("FAKE", log_dir=log_dir)

            success, message = manager.send_raw(b"abc")

            self.assertFalse(success)
            self.assertIn("not connected", message.lower())

    def test_send_raw_requires_complete_write(self):
        with tempfile.TemporaryDirectory() as log_dir:
            manager = SerialManager("FAKE", log_dir=log_dir)
            manager.ser = FakePort(write_result=2)
            manager.is_connected = True

            success, message = manager.send_raw(b"abc")

            self.assertFalse(success)
            self.assertIn("2 of 3", message)

    def test_send_raw_reports_write_timeout(self):
        with tempfile.TemporaryDirectory() as log_dir:
            manager = SerialManager("FAKE", log_dir=log_dir)
            manager.ser = FakePort(write_error=serial.SerialTimeoutException("blocked"))
            manager.is_connected = True

            success, message = manager.send_raw(b"abc")

            self.assertFalse(success)
            self.assertIn("timed out", message.lower())


class TestUARTControllerLifecycle(unittest.TestCase):
    def test_f4_power_set_uses_cmd_op_param_data_vector(self):
        controller = UARTController(formats_dir="formats")
        transport = FakeSerialManager()
        controller.serial_manager = transport

        success = controller.send_command(
            "F4_POWER_SET",
            {"op": 2, "param_id": 1, "desired_bitmap": 0x1F},
        )

        self.assertTrue(success)
        self.assertEqual(cobs_decode(transport.sent_data[0][1:])[:-2], bytes.fromhex("03 02 01 1F"))

    def test_send_command_line_fills_defaults_and_parses_numbers(self):
        controller = UARTController(formats_dir="formats")
        transport = FakeSerialManager()
        controller.serial_manager = transport

        self.assertTrue(controller.send_command_line("/send FOC_NODE_SPEED_RUN target_rpm=-300 limit_rpm=0x3E8"))

        self.assertEqual(
            cobs_decode(transport.sent_data[0][1:])[:-2],
            bytes.fromhex("0E 03 01 01 FE D4 01 F4 03 E8"),
        )

    def test_send_command_line_rejects_bad_input_without_sending(self):
        controller = UARTController(formats_dir="formats")
        transport = FakeSerialManager()
        controller.serial_manager = transport

        for line in ("/send", "/send NO_SUCH_CMD", "/send FOC_NODE_STOP param_id", "/send FOC_NODE_STOP param_id=x"):
            self.assertFalse(controller.send_command_line(line))
        self.assertEqual(transport.sent_data, [])

    def test_f4_power_response_parses_without_wire_target_id(self):
        controller = UARTController(formats_dir="formats")
        received = []
        controller.on_message_received_cb = lambda *message: received.append(message)
        payload = bytes.fromhex("81 01 00 1F 1F 02")

        controller._internal_on_message_received(0x03, payload)

        self.assertEqual(received[0][0], 0x03)
        self.assertEqual(
            received[0][2],
            {
                "response_op": "RESP_OK",
                "param_id": "F4_POWER",
                "status": "OK",
                "desired_bitmap": 0x1F,
                "commanded_bitmap": 0x1F,
                "power_status": 2,
            },
        )

    def test_light_control_roundtrip_through_controller(self):
        controller = UARTController(formats_dir="formats")
        transport = FakeSerialManager()
        controller.serial_manager = transport

        # TX: LIGHT_CONTROL_SET with mask 0x0101 (RGB1 + CAM_LED)
        success = controller.send_command(
            "LIGHT_CONTROL_SET",
            {"op": 2, "param_id": 0, "mask": 0x0101},
        )
        self.assertTrue(success)
        # Wire: CMD=0x0D, OP=0x02, PARAM=0x00, MASK=0x01 0x01
        self.assertEqual(cobs_decode(transport.sent_data[0][1:])[:-2], bytes.fromhex("0D 02 00 01 01"))

        # RX: response with commanded_mask 0x0101
        received = []
        controller.on_message_received_cb = lambda *message: received.append(message)
        payload = bytes.fromhex("81 00 00 01 01")
        controller._internal_on_message_received(0x0D, payload)

        self.assertEqual(received[0][0], 0x0D)
        self.assertEqual(
            received[0][2],
            {
                "response_op": "RESP_OK",
                "param_id": "LIGHT_CONTROL",
                "status": "OK",
                "commanded_mask": 0x0101,
            },
        )


    def test_successful_send_emits_one_tx_status(self):
        with tempfile.TemporaryDirectory() as formats_dir:
            controller = make_controller(formats_dir)
            transport = FakeSerialManager()
            controller.serial_manager = transport
            statuses = []
            controller.on_status_changed_cb = lambda *status: statuses.append(status)

            success = controller.send_command("PING", {})

            self.assertTrue(success)
            self.assertEqual(
                [tag for tag, _message, _color in statuses],
                ["TX"],
            )

    def test_failed_send_does_not_emit_tx_status(self):
        with tempfile.TemporaryDirectory() as formats_dir:
            controller = make_controller(formats_dir)
            transport = FakeSerialManager()
            transport.send_result = (False, "Serial port is not connected")
            controller.serial_manager = transport
            statuses = []
            controller.on_status_changed_cb = lambda *status: statuses.append(status)

            success = controller.send_command("PING", {})

            self.assertFalse(success)
            self.assertTrue(any(tag == "ERROR" for tag, _message, _color in statuses))
            self.assertFalse(any(tag == "TX" for tag, _message, _color in statuses))

    def test_disconnect_then_immediate_reconnect_starts_fresh_worker(self):
        with tempfile.TemporaryDirectory() as formats_dir:
            controller = make_controller(formats_dir)
            transport = FakeSerialManager()
            controller.serial_manager = transport

            try:
                self.assertTrue(controller.connect()[0])
                first_worker = controller.rx_worker
                self.assertTrue(transport.read_entered.wait(0.5))

                self.assertTrue(controller.disconnect())
                self.assertFalse(first_worker.is_alive())

                self.assertTrue(controller.connect()[0])
                second_worker = controller.rx_worker
                self.assertIsNot(first_worker, second_worker)
                self.assertTrue(second_worker.is_alive())
            finally:
                controller.disconnect()

    def test_repeated_connect_keeps_single_worker_and_port(self):
        with tempfile.TemporaryDirectory() as formats_dir:
            controller = make_controller(formats_dir)
            transport = FakeSerialManager()
            controller.serial_manager = transport

            try:
                self.assertTrue(controller.connect()[0])
                worker = controller.rx_worker

                success, message = controller.connect()

                self.assertTrue(success)
                self.assertEqual(message, "Already connected")
                self.assertIs(controller.rx_worker, worker)
                self.assertEqual(transport.connect_count, 1)
            finally:
                controller.disconnect()

    def test_repeated_disconnect_is_safe(self):
        with tempfile.TemporaryDirectory() as formats_dir:
            controller = make_controller(formats_dir)
            transport = FakeSerialManager()
            controller.serial_manager = transport

            self.assertTrue(controller.disconnect())
            self.assertTrue(controller.disconnect())

    def test_live_stopping_worker_blocks_reconnect(self):
        with tempfile.TemporaryDirectory() as formats_dir:
            controller = make_controller(formats_dir)
            controller.WORKER_JOIN_TIMEOUT = 0.01
            transport = NonReleasingSerialManager()
            controller.serial_manager = transport

            self.assertTrue(controller.connect()[0])
            worker = controller.rx_worker
            self.assertTrue(transport.read_entered.wait(0.5))

            try:
                self.assertFalse(controller.disconnect())
                success, message = controller.connect()
                self.assertFalse(success)
                self.assertIn("still stopping", message)
                self.assertEqual(transport.connect_count, 1)
            finally:
                transport._read_release.set()
                worker.join(0.5)


if __name__ == "__main__":
    unittest.main()
