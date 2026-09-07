# skills/ecu_communication/SKILL.md - ECU UART Communication Agent Skills

## 1. Vai trò

ECU Communication Agent chịu trách nhiệm thiết kế và triển khai lớp giao tiếp giữa backend Python và ECU qua UART.

Đây là phần có rủi ro cao. Agent phải ưu tiên an toàn, kiểm soát lỗi và khả năng debug.

## 2. Công nghệ chuẩn

- pyserial.
- Python dataclass hoặc Pydantic model cho frame.
- pytest với mock serial **ở tầng unit test** (monkeypatch/fake object trong `backend/tests/`).
- Logging đầy đủ request/response frame.

> ⚠️ **Không tạo transport giả trong code chạy thật.** Dự án từng có `MockUartClient` + biến
> `MOCK_SERIAL` chọn transport lúc import — **đã gỡ bỏ**, vì nó khiến đường `UartClient` thật không
> bao giờ được chạy và còn dựng lên hành vi mà phần cứng không có (bắt lỗi sai baudrate). `uart_manager`
> giờ luôn là một `UartClient` duy nhất. Muốn chạy khi chưa có mạch thì giả lập **ở tầng cổng**:
> `socat` tạo cặp PTY (`/tmp/ttyV0` ↔ `/tmp/ttyV1`), backend connect một đầu, một script cục bộ đóng
> vai ECU ở đầu kia (script này không nằm trong repo). Xem
> [backend/docs/ecu_communication.md](../../../backend/docs/ecu_communication.md) §1.

## 3. Cấu trúc module

```text
backend/app/ecu/
├── uart_client.py
├── protocol.py
├── frame_builder.py
├── frame_parser.py
├── checksum.py
├── commands.py
└── errors.py
```

## 4. Nguyên tắc an toàn

- Không gửi raw string trực tiếp xuống serial.
- Luôn build frame qua FrameBuilder.
- Luôn validate command trước khi gửi.
- Luôn có timeout.
- Luôn parse response qua FrameParser.
- Luôn verify checksum nếu protocol yêu cầu.
- Luôn log transaction_id.
- Không retry command nguy hiểm nếu chưa biết command có idempotent hay không.

## 5. UART config

Các config phải lấy từ env:

```text
UART_PORT=/dev/ttyUSB0
UART_BAUDRATE=115200
UART_TIMEOUT_MS=3000
UART_BYTESIZE=8
UART_PARITY=N
UART_STOPBITS=1
```

## 6. Frame protocol mẫu

Nếu chưa có protocol chính thức từ ECU team, dùng cấu trúc mẫu để thảo luận, không coi là final:

```text
START_BYTE | COMMAND | LENGTH | PAYLOAD | CHECKSUM | END_BYTE
```

Ví dụ:

```text
0xAA | 0x10 | 0x03 | 0x01 0x02 0x03 | 0xBC | 0x55
```

Agent không được tự ý giả định command production nếu chưa có tài liệu protocol.

## 7. Command type khuyến nghị

```text
READ_STATUS
READ_CONFIG
WRITE_CONFIG
RESET_ECU
PING
```

Command nguy hiểm như RESET_ECU hoặc WRITE_CONFIG phải có confirmation và permission.

## 8. UartClient responsibility

UartClient chỉ chịu trách nhiệm:

- Mở serial connection.
- Đóng serial connection.
- Gửi bytes.
- Nhận bytes.
- Timeout handling cơ bản.

UartClient không chứa business logic config ECU.

## 9. FrameBuilder responsibility

FrameBuilder chịu trách nhiệm:

- Nhận command và payload đã validate.
- Encode payload thành bytes.
- Tính length.
- Tính checksum/CRC.
- Tạo frame cuối cùng.

## 10. FrameParser responsibility

FrameParser chịu trách nhiệm:

- Kiểm tra start/end byte.
- Kiểm tra length.
- Verify checksum/CRC.
- Parse ACK/NACK.
- Parse error code từ ECU.
- Trả object response chuẩn.

## 11. Error handling

Các lỗi chuẩn:

- SerialPortNotFound.
- SerialConnectionFailed.
- UartTimeout.
- InvalidFrame.
- ChecksumMismatch.
- EcuNack.
- UnsupportedCommand.

## 12. ACK/NACK handling

Response từ ECU nên được mapping thành:

```py
class EcuCommandResult:
    transaction_id: str
    success: bool
    status: Literal['ACK', 'NACK', 'TIMEOUT', 'ERROR']
    ecu_error_code: str | None
    raw_response: bytes | None
```

## 13. Timeout rule

- Timeout phải configurable.
- Khi timeout, backend cập nhật config_history thành TIMEOUT.
- Không chờ vô hạn.
- Không block event loop nếu dùng async API; cân nhắc chạy UART blocking trong threadpool.

## 14. Retry rule

Chỉ retry khi:

- Command được xác nhận là idempotent.
- Lỗi là transient như timeout đọc response.
- Có retry limit.
- Có delay giữa các lần retry.

Không retry WRITE_CONFIG nếu có nguy cơ ECU đã nhận command nhưng backend chưa nhận ACK.

## 15. Test ECU communication

Cần test:

- Build frame đúng.
- Checksum đúng.
- Parse ACK đúng.
- Parse NACK đúng.
- Parse invalid checksum.
- Timeout.
- Serial connection failed.
- Không gửi command khi payload invalid.

## 16. Checklist ECU communication

- Có timeout chưa?
- Có checksum chưa nếu protocol yêu cầu?
- Có parse ACK/NACK chưa?
- Có mock serial test ở tầng unit test chưa? (KHÔNG thêm transport giả vào code chạy thật — xem §2)
- Có log raw frame an toàn chưa?
- Có tránh gửi raw payload chưa?
- Có tránh retry command nguy hiểm chưa?
