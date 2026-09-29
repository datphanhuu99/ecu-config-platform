# F4 UART Message Contract Implementation Plan

> **For agentic workers:** Execute tasks in order; use each task's acceptance criteria and verification command as its completion gate.

**Goal:** Make the PC UART terminal emit and decode the current ECU Core F4 COBS message contract so its command forms can control the F4 correctly.

**Architecture:** Keep the UART tool's public `FrameCodec.pack(msg_id, payload)` and `unpack()` tuple contract intact. Redefine its COBS raw payload from the retired `CMD | LEN_BE | PAYLOAD | CRC16_BE` shape to F4's `CMD | OP | PARAM | DATA... | CRC16_BE` shape. Thus `payload` in the Python layers is always `OP | PARAM | DATA...`; the YAML schemas own those fields, while the codec owns delimiters, COBS, CRC16/CCITT-FALSE, and the 128-byte F4 raw-frame limit.

**Tech Stack:** Python 3, `unittest`, PyYAML, existing COBS and CRC16/CCITT-FALSE implementations.

---

## Contract locked from F4 source

The implementation authority is the checked-out F4 source, not prior UART-tool YAML:

```
PC request:  00 | COBS(CMD | OP | PARAM | DATA... | CRC16_CCITT_FALSE_BE) | 00
F4 response: 00 | COBS(CMD | RESP_OP | PARAM | STATUS | DATA... | CRC16_CCITT_FALSE_BE) | 00
```

- No inner length field is present. F4 derives `DATA` length from decoded frame length.
- `OP`: `GET=0x01`, `SET=0x02`, `EXEC=0x03`; response operation is `RESP_OK=0x81` or `RESP_ERROR=0x82`.
- `target_id` is removed from both requests and responses. It must not be encoded in YAML payloads or expected by RX parsers.
- CRC covers every decoded byte before the CRC, in big-endian CRC order. COBS remains delimiter-framed with `0x00` at both ends.
- Maximum decoded raw frame is 128 bytes, hence `CMD | OP | PARAM | DATA` is at most 126 bytes before the two-byte CRC.

The F4 command source includes `PING=0x00`, `GET_STATUS=0x02`, `POWER_CONTROL=0x03`, `CONFIG=0x06`, `GET_ERROR=0x07`, `GET_UPTIME=0x09`, `DEBUG=0x0A`, `GET_INFO=0x0B`, `GET_BMS=0x0C`, `CONFIG_IMU=0x20`, `IMU_RAW_SAMPLE=0x40`, `IMU_RAW_STREAM_CTRL=0x41`, `IMU_RAW_STREAM_DATA=0x42`, and `CAN_PING_PONG_STATUS=0xF0`. `RESET_POWER=0x05` is obsolete. `POWER_CONTROL` parameters are F4 power `0x01`, F4 restart `0x02`, F1 power `0x03`, and F1 restart `0x04`.

### Task 1: Change COBS frame serialization to the F4 raw-message shape

**Goal:** Frame and validate `CMD | OP | PARAM | DATA | CRC` without changing the controller-to-codec API.

**Files:**

- Modify: `uart/frame_codec.py`
- Modify: `tests/test_protocol.py`

**Acceptance criteria:**

- [ ] `pack(0x00, b"\x01\x00")` produces a delimiter-framed COBS packet whose decoded bytes are `00 01 00 CRC_H CRC_L`; it contains neither an inner `LEN_BE` nor an extra target byte.
- [ ] `unpack()` round-trips a valid payload containing zero bytes and returns `(cmd, op_param_data)`.
- [ ] `unpack()` rejects a frame shorter than `CMD | OP | PARAM | CRC`, an invalid CRC, and a decoded raw frame larger than 128 bytes without raising from the RX worker.
- [ ] Legacy mode remains unchanged unless it is intentionally selected; the default COBS mode implements only the F4 contract.

**Steps:**

- [ ] Add tests first using a `FrameCodec` and `cobs_decode` to assert the exact decoded golden raw bytes. Use `crc16_ccitt(bytes.fromhex("000100"))` and `struct.pack(">H", ...)` to form the expected CRC.
- [ ] Replace the COBS `pack()` header construction with `raw_without_crc = bytes([msg_id]) + payload`; reject `len(raw_without_crc) + 2 > 128` with `ValueError`; append its big-endian CRC and COBS-encode it between `0x00` delimiters.
- [ ] Replace COBS `unpack()`'s `LEN_BE` parsing with: decode, require length `>= 5` and `<= 128`, split the final two CRC bytes, compare CRC over the preceding bytes, then append `(decoded[0], decoded[1:-2])`.
- [ ] Run: `rtk python -m unittest tests.test_protocol -v`
- [ ] Expected: every protocol test passes, including exact F4 golden-frame and rejection cases.

### Task 2: Synchronize command and response YAML with the F4 API

**Goal:** Make every UI-generated command and parsed response use `OP | PARAM | DATA` rather than the retired target-prefixed payload.

**Files:**

- Modify: `formats/commands.yaml`
- Modify: `formats/rx_messages.yaml`
- Modify: `tests/test_format_loader.py`

**Acceptance criteria:**

- [ ] Remove every `target_id` field from all TX entries; the first two TX fields are always `op` and `param_id`, followed only by command-specific data.
- [ ] Remove every RX `target_id` field and reduce each fixed `payload_len` by one; variable-length entries retain their schema but no longer consume a target byte.
- [ ] Replace `RESET_POWER` (`msg_id: 5`) with four `POWER_CONTROL` (`msg_id: 3`) command entries: F4 power GET/SET (`param_id: 1`), F4 restart GET/EXEC (`param_id: 2`), F1 power GET/SET (`param_id: 3`), F1 restart GET/EXEC (`param_id: 4`). Use F4's big-endian `uint16` masks and exact request data sizes: 1 byte for F4 power SET, 2 bytes for F1 power SET and F4 restart EXEC, and 3 bytes for F1 restart EXEC.
- [ ] Add RX variants selected by `msg_id` plus post-change length for `POWER_CONTROL`: success payload is `response_op | param_id | status | data...`, errors have exactly three payload bytes; retain F4 response payload data as 3 bytes (power), 9 bytes (restart), 5 bytes (F1 power), and 5 bytes (F1 restart), yielding total parsed payload lengths 6, 12, 8, and 8 respectively.
- [ ] Update status maps to include `BUSY=7` and `DEPENDENCY=8`; remove documentation that labels F4-supported status/power commands as unsupported.
- [ ] `FormatLoader.load_all()` loads the three YAML files; duplicate RX keys remain deterministic via `payload_len`.

**Steps:**

- [ ] Add a loader test that writes the real minimal F4-shape YAML variants for `POWER_CONTROL` and asserts `get_command("F4_POWER_SET")` and `get_rx_message(3, 6)` select the expected definitions.
- [ ] Apply the target-field and fixed-length migration across both YAML files.
- [ ] Preserve F4's specified big-endian fields: all F4/F1 power/restart masks; existing BMS, IMU stream period, status counters, uptime, and error-record multibyte values.
- [ ] Run: `rtk python -m unittest tests.test_format_loader -v`
- [ ] Expected: YAML loads successfully and length-specific response variants resolve deterministically.

### Task 3: Add controller-level golden-vector coverage

**Goal:** Prove a form submission sends the F4 command bytes and incoming F4 response bytes reach the existing parser/UI callback in the expected field layout.

**Files:**

- Modify: `tests/test_protocol.py`
- Modify: `tests/test_uart_lifecycle.py`
- Modify: `uart/controller.py` only if a test exposes a necessary error-reporting or maximum-frame boundary; otherwise leave it unchanged.

**Acceptance criteria:**

- [ ] A `PING` form submission emits raw decoded bytes `00 01 00 CRC_H CRC_L`.
- [ ] An F4 power SET submission for bitmap `0x1F` emits raw decoded bytes `03 02 01 1F CRC_H CRC_L`.
- [ ] A decoded F4 power success response `03 81 01 00 1F 1F 02 CRC_H CRC_L` is exposed to the parser as `response_op=129`, `param_id=1`, `status=0`, `desired_bitmap=31`, `commanded_bitmap=31`, and `power_status=2`—with no phantom `target_id`.
- [ ] Failed serial writes still do not emit a misleading `TX` notification; no UART worker lifecycle behavior is changed.

**Steps:**

- [ ] Extend the fake serial manager in the lifecycle test to retain the bytes passed to `send_raw`, call `controller.send_command`, COBS-decode the retained frame, and compare it to each raw golden vector excluding its calculated CRC suffix.
- [ ] Build a valid response through `FrameCodec.pack(0x03, bytes([0x81, 0x01, 0x00, 0x1F, 0x1F, 0x02]))`; feed it to `_internal_on_message_received` after the codec output is unpacked; assert the callback's mapped fields.
- [ ] Do not modify `RXWorker`, serial timeouts, or Textual screen ownership: this is a `protocol-format` change only, not a `uart-worker` or `serial-io` behavior change.
- [ ] Run: `rtk python -m unittest tests.test_protocol tests.test_uart_lifecycle -v`
- [ ] Expected: exact command vectors, RX parsing, and existing lifecycle/error-notification tests pass.

### Task 4: Publish the protocol boundary and run the regression suite

**Goal:** Make future operators aware that UART tool and F4 firmware must be upgraded together, and establish the verification boundary.

**Files:**

- Modify: `README.md`
- Modify: `docs/architecture/README.md`
- Modify: `docs/session_notes.md`

**Acceptance criteria:**

- [ ] Documentation states the exact F4 raw message layout, CRC/COBS properties, and lack of `target_id`/inner length.
- [ ] README calls `formats/commands.yaml` and `formats/rx_messages.yaml` the current F4 contract and identifies `POWER_CONTROL=0x03` as the power/restart command family.
- [ ] Session note records the F4 firmware revision/commit used as source authority and the remaining hardware verification gap.
- [ ] No presets, logs, serial-port settings, firmware files, or F4 workspace files are modified by this task.

**Steps:**

- [ ] Replace the obsolete framing statement in `README.md` and architecture notes with the locked raw-frame layout above.
- [ ] Cite the firmware evidence path `factory_ecu/firmware/ECU_CORE_STM32F4/User/Components/Comm/Src/comm_component.c` and commit `06ad73d`; record later command additions from `c209d56`, `38928b7`, and `d56ac51`.
- [ ] Run: `rtk python -m unittest discover -s tests -p 'test_*.py' -v && rtk python -m compileall main.py uart protocol ui && rtk python main.py --help`
- [ ] Expected: all unit tests pass, Python files compile, and the CLI help exits successfully.
- [ ] Perform a manual ECU/serial-loopback smoke test: connect at the F4's configured UART settings, send PING then F4 power GET, capture raw TX/RX logs, and compare COBS-decoded bytes to Task 3 vectors. Record absence of F4 hardware or loopback as an explicit verification gap.

## Risks and decision gates

- This is an intentional, non-backward-compatible protocol migration. An old F4 build expecting `CMD | LEN_BE | PAYLOAD` will not interoperate with the updated tool; no automatic fallback is planned because an ambiguous decode could control hardware incorrectly.
- Runtime classification: `protocol-format`, with compatibility risk to a live F4. The UART worker, pyserial timeouts, reconnect semantics, Textual lifecycle, preset format, and logging ownership are out of scope.
- Before implementation, confirm the target F4 is at or beyond `06ad73d` and that the desired command set includes the currently checked-out power/restart additions. If the flashed firmware is older, select that firmware revision as contract authority instead of applying this plan.
