# Các Mẫu Dữ liệu Gọi API (API Request Examples)

Dưới đây là các payload JSON tiêu chuẩn để giao tiếp với hệ thống Backend. Bộ tài liệu này đặc biệt hữu ích cho đội ngũ Frontend.

---

## 1. Thiết kế/Tạo Cấu trúc Lệnh (Create Command Schema)
**Endpoint**: `POST /api/v1/tx-commands/`

Tạo một lệnh để cấu hình Thông số Chạy (Mode, Speed).
```json
{
  "id": 5,
  "name": "Config Run Parameters",
  "description": "Lệnh cấu hình chế độ và tốc độ của xe",
  "payloads": [
    {
      "name": "Mode",
      "size": 1,
      "description": "Chế độ chạy",
      "type": "SELECT",
      "options": [
        { "name": "Eco", "value": "1" },
        { "name": "Normal", "value": "2" },
        { "name": "Sport", "value": "3" }
      ]
    },
    {
      "name": "Speed",
      "size": 2,
      "description": "Tốc độ giới hạn (vòng/phút)",
      "type": "INPUT",
      "value": "3000"
    }
  ]
}
```
*(Lưu ý: Không được đặt 2 Payload trùng tên, ví dụ 2 cục tên `Mode`. API sẽ trả lỗi 400 ngay lập tức).*

---

## 2. Gửi Lệnh Xuống ECU (Send Command)
**Endpoint**: `POST /api/v1/ecu/5/send`

Khác với khi Tạo lệnh, lúc Gửi lệnh chúng ta **không cần truyền lại toàn bộ thiết kế phức tạp**. Hệ thống Backend đã tự động map với cấu trúc lệnh ID số `5` trong Database. 
Bạn chỉ cần truyền giá trị cuối cùng (Value) dưới dạng Flat Dictionary (Key - Value).

```json
{
  "payload": {
    "Mode": 3,
    "Speed": 4500
  }
}
```
**Bảo vệ Dữ liệu:**
- Nếu bạn truyền `"Mode": 9` (không có trong tuỳ chọn 1, 2, 3), hệ thống sẽ từ chối gửi xuống phần cứng (HTTP 400).
- Nếu bạn cố tình gửi `"Speed": 70000` (Vượt quá sức chứa của 2 byte là `65535`), hệ thống cũng từ chối để tránh treo MCU (HTTP 400).
