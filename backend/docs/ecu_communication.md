# Giao tiếp Mạch Phần cứng (ECU Communication)

Phân hệ này chịu trách nhiệm gửi lệnh xuống phần cứng (ECU) thông qua cổng UART (COM/ttyUSB).

## 1. Kiến trúc Client UART
Giao tiếp UART được duy trì bởi một Singleton Object `uart_manager` — một instance `UartClient` (pyserial) khai báo ở cuối [uart_client.py](../app/ecu/connection/uart_client.py).

- **Chỉ có một đường giao tiếp duy nhất.** Không có transport giả lập nào trong code: biến `MOCK_SERIAL` và `MockUartClient` **đã bị gỡ bỏ** và không được thêm lại. Lý do: nhánh mock khiến đường `UartClient` thật không bao giờ được chạy, đồng thời dựng lên hành vi mà phần cứng không có (mock bắt được lỗi sai baudrate, `serial.Serial()` thật thì không).
- **Muốn chạy khi chưa có mạch thì giả lập ở tầng cổng, không phải tầng code:** trên Linux/WSL dùng `socat` tạo cặp PTY (`/tmp/ttyV0` ↔ `/tmp/ttyV1`), backend connect vào một đầu, một script cục bộ đóng vai ECU ở đầu kia. Nhờ vậy mọi byte vẫn đi qua đúng `UartClient` sẽ chạy với mạch thật. Script này không được commit vào repo.
- Quản lý trạng thái kết nối độc lập.
- Sử dụng `threading.Lock()` để đảm bảo an toàn (Thread-safe) nếu có nhiều request API truy cập cổng UART cùng lúc.
- Lắng nghe cổng và báo lỗi 500 nếu mất kết nối phần cứng.

## 2. Luồng gửi lệnh (TX Flow)

Mỗi khi có HTTP Request yêu cầu gửi lệnh xuống mạch (`POST /api/v1/ecu/{id}/send`), hệ thống sẽ chạy qua các bước sau:

1. **Lấy Schema gốc**: Query lấy `TxCommand` (kèm Payloads) từ Database.
2. **Sắp xếp**: Order các Payload theo đúng thứ tự `sequence`.
3. **Validation Khắt khe**: Với từng biến truyền xuống, `EcuCommandValidator` sẽ kiểm tra:
   - Biến có bị thiếu không?
   - Biến có phải là số nguyên (Integer) hợp lệ không?
   - Nếu Payload dạng `SELECT`, biến có nằm trong danh sách `options` cấu hình trong DB không? (Bảo vệ mạch khỏi dữ liệu rác).
   - Biến có vượt quá kích thước byte (`size`) cho phép không? (Chống OverflowError).
4. **Đóng gói Byte (Pack Bytes)**: Chuyển đổi số thành chuỗi byte (Big-endian).
5. **Đóng Khung (Frame Builder)**: Ghép `CMD(1) + Length(2) + Data(n)`, tính `CRC16/CCITT-FALSE` trên toàn bộ phần đó rồi nối 2 byte CRC vào cuối, cuối cùng mã hóa `COBS` (tự thêm byte phân tách `0x00`). Tất cả trường nhiều byte đều Big-Endian.
6. **Gửi UART**: `uart_manager` đẩy luồng byte xuống mạch vật lý.

## 3. Sơ đồ Hoạt động
```mermaid
sequenceDiagram
    participant Client
    participant APIRoute
    participant EcuService
    participant Validator
    participant UartClient
    participant ECU_Hardware

    Client->>APIRoute: POST /ecu/5/send (JSON)
    APIRoute->>EcuService: Forward Request
    EcuService->>Validator: Validate Data vs DB Schema
    Validator-->>EcuService: Dữ liệu hợp lệ (Safe)
    EcuService->>EcuService: Build Frame (COBS + CRC)
    EcuService->>UartClient: send_frame(bytes)
    UartClient->>ECU_Hardware: Truyền điện qua UART
    UartClient-->>EcuService: write() thành công (KHÔNG chờ ACK)
    EcuService-->>APIRoute: Trả về chuỗi Hex
    APIRoute-->>Client: HTTP 200 OK
```

> **Lưu ý:** HTTP 200 ở đây chỉ có nghĩa "đã đẩy byte xuống cổng thành công", **không** phải "ECU đã nhận và chấp nhận lệnh". Chưa có spec ACK/NACK nên `send_command_to_ecu` không chờ phản hồi.

## 4. Luồng nhận (RX Flow) — trạng thái hiện tại

Chiều nhận mới có **một nửa**, cần đọc kỹ trước khi code tiếp:

| Thành phần | Trạng thái |
|---|---|
| `UartClient.receive_frame()` | Có — hút byte đã sẵn trong buffer RX (`in_waiting > 0`), **không chờ** timeout |
| [frame_parser.py](../app/ecu/protocol/frame_parser.py) `parse_frame()` | Có — nghịch đảo của `build_frame`, trả `None` khi frame không đọc được, kèm cờ `crc_ok` |
| `GET /api/v1/ecu/logs` | Có — drain tối đa 20 frame mỗi lần poll, ghi vào `comm_log` (RAM, 200 entry) |
| **Spec frame phản hồi của ECU** | **CHƯA CÓ** — `parse_frame` đang *giả định* ECU dùng lại đúng khung của chiều gửi |
| **RX Command (cấu hình lệnh nhận)** | **CHƯA CÓ ở backend** |

### RX Command

Frontend đã có màn hình **RX Command** (`ReceivingCommandConfig.tsx`) gọi `/api/v1/rx-commands` qua
`rxCommandApi.ts`, với model dữ liệu riêng: mỗi `RxPayload` chứa nhiều `RxPayloadOption`, mỗi option
có `size` (byte) và có thể tách nhỏ thành các `RxPayloadOptionBit` (`start_bit` + `length`).

Backend **chưa có** model, DTO, repository, service hay route nào cho phần này — router hiện chỉ
đăng ký `tx-commands` và `ecu` ([router.py](../app/api/v1/router.py)). Mọi thao tác trên màn hình RX
Command sẽ nhận 404.

Khi triển khai, bám đúng cấu trúc `tx_command` đang có (model → DTO → repository → validator →
service → route) và **không** hardcode cách bóc byte: cấu trúc bit/byte phải đọc từ DB đúng như
chiều TX đang làm.
