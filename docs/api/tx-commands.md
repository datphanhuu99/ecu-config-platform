# API Contract: TX Commands

Tài liệu này ghi chú lại hợp đồng các API liên quan đến lệnh truyền (TX) từ hệ thống xuống phần cứng ECU.

## 1. REST Endpoints

### Quản lý cấu hình TX
Quản lý schema của các lệnh truyền.
- **GET /api/v1/tx-commands**: Lấy danh sách cấu hình lệnh TX.
- **POST /api/v1/tx-commands**: Tạo cấu hình lệnh TX mới.
- **PUT /api/v1/tx-commands/{id}**: Cập nhật cấu hình lệnh TX (Deep upsert, cập nhật đệ quy các payload con).
- **DELETE /api/v1/tx-commands/{id}**: Xóa cấu hình lệnh. Trả `204 No Content` (không có body).

### Điều khiển gửi (Triggers)
- **POST /api/v1/ecu/{id}/send**: Kích hoạt gửi một bản tin theo cấu hình TX Command xuống ECU.
  - **Payload**: Gồm các giá trị động cho từng trường tương ứng với cấu hình của lệnh TX đó. Giá trị là số nguyên thập phân không dấu (không chấp nhận `0x..`).
  - **Response 200**: `{ "success": true, "message": "Command sent", "frame_hex": "..." }` với `frame_hex` là raw frame (hex) đã đóng gói và gửi.
  - **400**: Thiếu giá trị, giá trị không hợp lệ hoặc vượt phạm vi của trường.
  - **409**: Chưa kết nối UART. **500**: Ghi xuống cổng lỗi.

### Quy tắc validate
- Tên command, tên payload và tên option không được để trống (sau khi bỏ khoảng trắng hai đầu).
- Tên payload và tên option duy nhất trong phạm vi cha, không phân biệt hoa thường và bỏ khoảng trắng hai đầu.
- Payload kiểu `SELECT` bắt buộc phải có ít nhất 1 `option`; payload kiểu `INPUT` không được chứa `options`.
- Giá trị của option và giá trị mặc định (INPUT) là số nguyên thập phân không dấu, nằm trong `0 .. 2^(8*size) - 1`.
