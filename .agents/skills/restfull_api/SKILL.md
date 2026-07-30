# skills/restfull_api/SKILL.md - Tiêu chuẩn RESTful API

## 1. Mục tiêu và Vai trò

API Agent chịu trách nhiệm thiết kế hệ thống giao tiếp RESTful API giữa Frontend và Backend (FastAPI).

Yêu cầu bắt buộc:
- Tuân thủ nguyên tắc REST.
- Giao diện (Interface) API phải rõ ràng, dễ dự đoán và dễ đọc.
- Bắt buộc có Versioning (VD: `/api/v1/...`).
- Tất cả các Request và Response phải được kiểm soát bằng schema (Pydantic DTOs).

## 2. Quy tắc Đặt tên Endpoint (Naming Convention)

- **Danh từ số nhiều**: Luôn dùng danh từ số nhiều để mô tả Resource (Tài nguyên).
  - Sai: `/api/v1/tx-command`, `/api/v1/createCommand`
  - Đúng: `/api/v1/tx-commands`
- **Kebab-case**: URL phải viết chữ thường và phân cách các từ bằng dấu gạch ngang `-`.
  - Sai: `/api/v1/tx_commands`, `/api/v1/txCommands`
  - Đúng: `/api/v1/tx-commands`
- **Tập trung vào Resource**: Không đặt tên API theo hành động (Action).
  - Sai: `POST /api/v1/tx-commands/update`
  - Đúng: `PUT /api/v1/tx-commands/{id}`

## 3. Quy tắc HTTP Methods

- **GET**: Lấy dữ liệu (Ví dụ: Lấy danh sách hoặc 1 Command).
- **POST**: Tạo mới dữ liệu.
- **PUT**: Cập nhật toàn bộ (Toàn phần) một đối tượng. (Trong hệ thống này, dùng PUT cho thuật toán Sync nested data).
- **PATCH**: Cập nhật một phần nhỏ dữ liệu.
- **DELETE**: Xóa dữ liệu.

## 4. Quy tắc Dữ liệu Lồng nhau (Nested Data)

Khi thiết kế API cho các cấu trúc phức tạp (Cha - Con - Cháu) như `TxCommand -> Payload -> PayloadOption`, phải tuân thủ nguyên tắc "Gói Dữ Liệu Lớn":
- **Tạo mới (POST)**: Gửi 1 cục JSON bự chứa toàn bộ dữ liệu cha và con. ID của con không bắt buộc.
- **Cập nhật (PUT)**: Gửi lại toàn bộ cục JSON bự.
  - Các đối tượng con CÓ ID: Hiểu là cập nhật.
  - Các đối tượng con KHÔNG CÓ ID: Hiểu là tạo mới.
  - Các đối tượng bị biến mất khỏi mảng: Hiểu là cần bị xóa đi.

## 5. Quy tắc Response và HTTP Status Code

Không cần thiết phải bọc response trong `{ "success": true, "data": ... }` một cách dư thừa. Hãy trả thẳng mảng JSON (Array) hoặc đối tượng JSON (Object) vì bản thân cấu trúc HTTP đã có Status Code làm nhiệm vụ báo thành công/thất bại.

### Status Code Bắt Buộc:
- **200 OK**: Các tác vụ GET, PUT, PATCH, DELETE thành công.
- **201 Created**: Tạo mới (POST) thành công. Khai báo bằng `status_code=status.HTTP_201_CREATED`.
- **400 Bad Request**: Input sai logic nghiệp vụ (VD: Trùng ID, ID param không khớp ID body).
- **404 Not Found**: Resource không tồn tại (VD: ID không có trong DB).
- **422 Unprocessable Entity**: Lỗi validate cấu trúc dữ liệu đầu vào (Do Pydantic tự động bắt, không cần code tay).
- **500 Internal Server Error**: Lỗi server nội bộ.

## 6. Quy tắc Xử lý lỗi (Error Handling)

- **CẤM** trả ra Frontend các thông báo lỗi kỹ thuật thô của Database (như lỗi SQL constraints, psycopg2 errors).
- Đẩy toàn bộ logic báo lỗi xuống **Service Layer** thông qua việc `raise HTTPException()`.
- Tầng API Route chỉ làm nhiệm vụ: Bắt Request -> Đưa cho Service -> Nhận kết quả -> Trả Response ra ngoài.

## 7. Quy tắc DTOs (Data Transfer Objects)

- Phải phân tách rạch ròi các DTO đọc (Read) và DTO ghi (Create/Update). Không dùng chung một DTO cho cả 2 thao tác.
- **Response Model**: Luôn khai báo thuộc tính `response_model` trong `@router.get/post...` để Swagger UI tự động generate tài liệu chính xác.
- Các thuộc tính ID của mảng lồng nhau phải luôn có kiểu `Optional[int]` để cho phép Frontend linh hoạt bỏ trống khi muốn tạo mới node con.

## 8. Checklist Dành Cho Agent

Khi code API, Agent hãy tự hỏi các câu sau:
1. URL đã dùng danh từ số nhiều và định dạng kebab-case chưa?
2. Đã cấu hình `response_model` và `status_code` ở Decorator của FastAPI chưa?
3. Đã chia các class DTO rành mạch chưa? (Tránh việc vô tình làm lộ dữ liệu nội bộ ra ngoài).
4. Đã ném các đoạn code kiểm tra (check exists, check conflict) xuống Service chưa, hay vẫn đang viết bừa bãi ở Route?
