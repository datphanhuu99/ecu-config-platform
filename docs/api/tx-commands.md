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
  - **Payload**: Gồm các giá trị động cho từng trường tương ứng với cấu hình của lệnh TX đó.
  - **Response 200**: Trả về raw frame byte (hex) đã đóng gói và gửi.
