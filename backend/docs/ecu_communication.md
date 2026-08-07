# Giao tiếp Mạch Phần cứng (ECU Communication)

Phân hệ này chịu trách nhiệm gửi lệnh xuống phần cứng (ECU) thông qua cổng UART (COM/ttyUSB).

## 1. Kiến trúc Client UART
Giao tiếp UART được duy trì bởi một Singleton Object `uart_manager` (Class `UartClient`).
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
5. **Đóng Khung (Frame Builder)**: Bọc Byte bằng Header `0xAA 0xBB`, `Command ID`, tính `CRC16/CCITT-FALSE` để kiểm tra toàn vẹn dữ liệu, và kết thúc bằng mã hóa `COBS` để tránh trùng lặp byte kết thúc (`0x00`).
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
    UartClient-->>EcuService: ACK (Thành công)
    EcuService-->>APIRoute: Trả về chuỗi Hex
    APIRoute-->>Client: HTTP 200 OK
```
