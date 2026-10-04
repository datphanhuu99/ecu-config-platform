---
name: ecu-communication
description: Phát triển, debug và test giao tiếp hai chiều giữa frontend, FastAPI backend và ECU simulator qua UART/PTY, COBS và CRC16.
---

# ECU Communication Domain

## Luồng hệ thống

```text
TX: Frontend → REST/API → UartClient → UART/PTY → ECU
RX: ECU → UART/PTY → UartReceiver → Parser/Dispatcher → REST/WebSocket/UI
```

## Discovery bắt buộc

- Xác định frame layout, delimiter, command ID, payload length, byte order, COBS variant và CRC16 variant.
- Đọc implementation parser/encoder, UartClient, dispatcher, simulator và test trước khi sửa.
- Xác định port, baudrate, timeout, reconnect, thread/async boundary và log persistence.

## Protocol invariants

- Không tự suy đoán CRC polynomial, initial value, byte order hoặc frame boundary.
- Kiểm tra frame length trước khi đọc payload.
- Decode COBS và validate CRC trước khi dispatch.
- Frame lỗi không được làm chết RX loop.
- Phân biệt `raw frame`, `decoded frame` và `parsed domain data`.
- Không block reader bằng database, network hoặc xử lý chậm.

## TX/RX test matrix

- Encode/decode round-trip.
- CRC đúng/sai.
- Payload rỗng, biên, lớn, thiếu và thừa byte.
- Command hợp lệ/không hợp lệ.
- ACK, telemetry, custom command.
- Disconnect, reconnect, timeout và partial frame.
- REST/WebSocket không mất hoặc nhân đôi event.

## Safety

Không tự chạy `sudo`, thay đổi permission thiết bị, bật Docker `privileged`, xóa log/database hoặc gửi command thật nếu chưa có approval.

## Completion gate

Protocol behavior có test, simulator và backend thống nhất, log đủ debug nhưng không lộ secret, và manual/runtime evidence được ghi lại khi cần.

## Quy trình protocol

1. Ghi rõ frame layout: preamble, length, address/command, payload, checksum, terminator và byte order.
2. Tách framing, COBS encode/decode, CRC16, message parser, transport và domain command thành các lớp riêng.
3. Xác định state machine: disconnected, connecting, ready, transmitting, waiting response, timeout, retry và fault.
4. Quy định timeout, retry budget, duplicate response, out-of-order frame, malformed frame và resynchronization.
5. Dùng simulator/PTY/fixture deterministic; không dùng ECU thật để thử nghiệm đầu tiên.
6. Log frame ở dạng redacted/hex có correlation id, direction và timestamp; không log dữ liệu nhạy cảm vô điều kiện.

## Invariant

- CRC chỉ được coi là hợp lệ sau khi kiểm tra đúng polynomial, initial value, reflection và byte order.
- Không gửi command mới khi channel chưa sẵn sàng hoặc đang có request độc quyền.
- Không retry command có side effect nếu protocol không có idempotency/sequence protection.
- Parser phải giới hạn frame length để chống memory exhaustion.
- Disconnect phải giải phóng handle, task, buffer và thông báo state nhất quán cho consumer.

## Coding standard cho protocol

- Dùng type/model có tên cho frame, command, response và state; không truyền tuple/dict không có schema qua nhiều tầng.
- Tách pure function khỏi I/O: `encode_frame`, `decode_frame`, `calculate_crc`, `parse_message` phải test được không cần thiết bị.
- Tên field phải ghi rõ unit và byte order (`timeout_ms`, `payload_length`, `little_endian`); không dùng số magic cho command/status.
- Tách framing, parser, transport và domain command; adapter chuyển protocol result thành domain result.
- Boundary phải validate length, opcode, version, checksum và payload range trước khi xử lý.

## Reliability checklist

- Bounded buffer và maximum frame size chống memory exhaustion.
- Timeout dùng monotonic clock; retry có giới hạn và backoff.
- Không retry command có side effect nếu thiếu idempotency/sequence protection.
- Correlation/sequence number phát hiện duplicate hoặc out-of-order response.
- Partial read, zero-byte read, malformed frame, disconnect và reconnect đều có test.
- Log direction, timestamp, state, command và frame summary; redact payload nhạy cảm.
