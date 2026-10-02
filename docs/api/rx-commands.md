# API Contract: RX Commands

Tài liệu này ghi chú lại hợp đồng các API liên quan đến lệnh nhận (RX) và việc giải mã luồng telemetry từ ECU đẩy lên.

## 1. REST Endpoints

### Quản lý cấu hình RX
Quản lý schema dùng để decode cho các telemetry frames từ ECU.
- **GET /api/v1/rx-commands**: Lấy cấu trúc 4 tầng (Command -> Payload -> Option -> Bit).
- **POST /api/v1/rx-commands**: Tạo schema mới. Các thông tin cấu hình sẽ tự động được đồng bộ vào `RxRegistry` in-memory.
- **PUT /api/v1/rx-commands/{id}**: Cập nhật schema đang có.
- **DELETE /api/v1/rx-commands/{id}**: Xóa cấu hình lệnh nhận. Trả `204 No Content` (không có body).

### Quy tắc dữ liệu
- `payloads[].type` chỉ nhận `INPUT` hoặc `SELECT` (chữ hoa). Giá trị khác, kể cả `input`, bị từ chối với `422`.
- Tên payload, option, bit duy nhất trong phạm vi cha, không phân biệt hoa thường.
