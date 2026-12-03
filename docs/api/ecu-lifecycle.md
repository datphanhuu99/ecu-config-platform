# API Contract: ECU & WebSocket

Tài liệu này mô tả cách quản lý kết nối vật lý với bo mạch ECU và luồng log thời gian thực qua WebSocket.

## 1. ECU Connection Lifecycle (REST)

Quản lý vòng đời kết nối tới cổng Serial (UART):
- **GET /api/v1/ecu/ports**: Trả về danh sách các COM / TTY ports đang có trên hệ thống máy Host.
- **GET /api/v1/ecu/status**: Xem trạng thái kết nối UART hiện tại.
- **POST /api/v1/ecu/connect**: 
  - **Payload**: `{ "port": "COM3", "baudrate": 115200 }`
  - **Response 200**: `{ "success": true, "message": "Connected successfully" }`
  - **400**: Không mở được cổng (cổng không tồn tại, baudrate không hợp lệ, bị chiếm).
- **POST /api/v1/ecu/disconnect**: Ngắt kết nối UART. **Response 200**: `{ "success": true, "message": "Disconnected successfully" }`.
- **POST /api/v1/ecu/{id}/send**: Gửi lệnh TX (xem [tx-commands.md](tx-commands.md)). **409** nếu chưa kết nối UART, **500** nếu ghi xuống cổng lỗi.
- **POST /api/v1/ecu/send-raw**: Gửi frame COBS thô dạng hex (`{ "hex": "..." }`, trailing `00` tùy chọn). Validate COBS + CRC16 trước khi ghi xuống UART.
- **POST /api/v1/ecu/send-raw-text**: Gửi chuỗi free-style (`{ "text": "..." }`), không bọc COBS/CRC16 và tự chuẩn hóa kết thúc bằng `\r\n` (`0x0D 0x0A`, tối đa 256 byte tính cả `\r\n`). **422** nếu rỗng hoặc vượt giới hạn, **409** nếu chưa kết nối UART.

- **GET /api/v1/ecu/logs**: Lấy trực tiếp (one-shot fallback) 200 bản ghi log gần nhất (gồm cả chiều TX và RX).

> **Chiều RX:** Hệ thống nhận song song frame COBS (kết thúc bằng `0x00`) và dòng free-style text không COBS (kết thúc bằng `\r\n`, được log dưới `command: "FREE TEXT"` và `data: { "text": "..." }`).

---

## 2. WebSocket: Realtime Log Stream

**Endpoint**: `ws://localhost:8000/api/v1/ecu/ws/logs`

Mọi event RX/TX trong hệ thống đều được push xuống frontend qua WebSocket dưới định dạng chuẩn `EcuLogEntry`.

### 2.1. Handshake & Snapshot
Ngay khi connect thành công, backend sẽ gửi một cục snapshot chứa tối đa 200 logs cuối cùng.
```json
{
  "type": "snapshot",
  "entries": [
     // ... danh sách các EcuLogEntry
  ]
}
```

### 2.2. Realtime Entry
Mỗi khi có một frame tới hoặc gửi đi, backend gửi một object riêng lẻ:
```json
{
  "type": "entry",
  "entry": {
    "id": 1234,
    "direction": "RX",
    "raw_frame_hex": "021008040BB85505A71D00",
    "parsed_data": {
      "success": true,
      "command": "Engine Telemetry (0x10)",
      "data": {
        "RPM": 3000,
        "Temperature": 85
      },
      "message": null,
      "raw_cmd_hex": "100BB85505"
    },
    "timestamp": "2026-09-18T08:43:14.675659+00:00"
  }
}
```

### 2.3. Cấu trúc EcuLogEntry.parsed_data
- `success`: `true` nếu decode thành công (CRC đúng, opcode tồn tại). `false` nếu CRC sai hoặc frame lỗi.
- `command`: Tên lệnh kèm opcode (VD: `Engine Telemetry (0x10)`), nếu không decode được trả về `Unknown (0xXX)`.
- `data`: Payload dictionary của dữ liệu thực tế (chỉ có khi `success=true`).
- `message`: Chứa mã lỗi hoặc string giải thích nếu `success=false`.
- `raw_cmd_hex`: Dữ liệu hex sau khi giải mã COBS và loại bỏ CRC16 (chỉ chứa CMD và Payload).
