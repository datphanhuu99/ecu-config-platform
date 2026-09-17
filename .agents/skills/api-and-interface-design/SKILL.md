---
name: api-and-interface-design
description: Thiết kế interface ổn định giữa frontend-backend, module, database, ECU và AI provider.
---

# API và Interface Design

## Nguyên tắc

- Interface phải làm đúng việc.
- Xác định owner, consumer, input/output, error, lifecycle và compatibility.
- Không leak implementation detail.
- Mọi behavior observable có thể trở thành contract.
- Ưu tiên mở rộng interface hơn là fork nhiều version.
- Bắt buộc có Versioning (VD: `/api/v1/...`).

## Quy trình

1. Liệt kê consumer hiện tại và tương lai.
2. Định nghĩa contract và invariant.
3. Xác định validation ở boundary.
4. Kiểm tra failure, timeout, retry, ordering và idempotency.
5. Viết contract test và migration plan nếu cần.

## Không được làm

- Không dùng `any` hoặc silent fallback để che interface chưa rõ.
- Không để provider-specific type rò vào domain.
- Không đổi field/error/status/byte layout mà không đánh giá consumer.

## Quy trình thiết kế contract

1. Liệt kê consumer, use case, ownership của field và compatibility requirement.
2. Chọn resource/action phù hợp; ưu tiên resource-oriented API, dùng action endpoint khi thao tác không thể biểu diễn tự nhiên bằng CRUD.
3. Định nghĩa request, response, error envelope, status code, auth scope, timeout và idempotency.
4. Quy định rõ nullable, omitted, default, enum, timezone, unit, precision và format của từng field.
5. Xác định pagination/filter/sort, giới hạn payload, rate limit và behavior khi dependency lỗi.
6. Viết contract example và test trước khi triển khai consumer; cập nhật docs cùng change.

## Compatibility rules

- Thêm field optional thường backward-compatible; đổi meaning, type, requiredness, enum hoặc status code cần xem là breaking risk.
- Không đổi tên field/endpoint chỉ vì style nếu còn consumer; cung cấp migration path.
- Client không được phụ thuộc vào field undocumented hoặc thứ tự JSON.
- Error phải machine-readable và có correlation id; message hiển thị cho user không thay thế error code.
- WebSocket/message/event cũng cần schema version, sequencing, ack/error và reconnect behavior.

## Quy tắc Đặt tên Endpoint (Naming Convention)

- **Danh từ số nhiều**: Luôn dùng danh từ số nhiều để mô tả Resource. Ví dụ:
  - Sai: `/api/v1/tx-command`, `/api/v1/createCommand`
  - Đúng: `/api/v1/tx-commands`
- **Kebab-case**: URL phải viết chữ thường và phân cách các từ bằng dấu gạch ngang `-`. Ví dụ:
  - Sai: `/api/v1/tx_commands`, `/api/v1/txCommands`
  - Đúng: `/api/v1/tx-commands`
- **Tập trung vào Resource**: Không đặt tên API theo hành động (Action). Ví dụ:
  - Sai: `POST /api/v1/tx-commands/update`
  - Đúng: `PUT /api/v1/tx-commands/{id}`

## Quy tắc HTTP Methods

- **GET**: Lấy dữ liệu (Ví dụ: Lấy danh sách).
- **POST**: Tạo mới dữ liệu.
- **PUT**: Cập nhật toàn bộ (Toàn phần) một đối tượng.
- **PATCH**: Cập nhật một phần nhỏ dữ liệu.
- **DELETE**: Xóa dữ liệu.

## Quy tắc Response và HTTP Status Code

Không cần thiết phải bọc response trong `{ "success": true, "data": ... }` một cách dư thừa. Hãy trả thẳng mảng JSON (Array) hoặc đối tượng JSON (Object) vì bản thân cấu trúc HTTP đã có Status Code làm nhiệm vụ báo thành công/thất bại.

### Status Code Bắt Buộc:
- **200 OK**: Các tác vụ GET, PUT, PATCH, DELETE thành công.
- **201 Created**: Tạo mới (POST) thành công. Khai báo bằng `status_code=status.HTTP_201_CREATED`.
- **400 Bad Request**: Input sai logic nghiệp vụ (VD: Trùng ID, ID param không khớp ID body).
- **404 Not Found**: Resource không tồn tại (VD: ID không có trong DB).
- **422 Unprocessable Entity**: Lỗi validate cấu trúc dữ liệu đầu vào (Do Pydantic tự động bắt, không cần code tay).
- **500 Internal Server Error**: Lỗi server nội bộ.

## Quy tắc Xử lý lỗi (Error Handling)

- Cấm trả ra Frontend các thông báo lỗi kỹ thuật thô của Database (như lỗi SQL constraints, psycopg2 errors).
- Đẩy toàn bộ logic báo lỗi xuống Service Layer thông qua việc `raise HTTPException()`.
- Tầng API Route chỉ làm nhiệm vụ: Bắt Request -> Đưa cho Service -> Nhận kết quả -> Trả Response ra ngoài.

## Verification

Contract test pass, documentation khớp implementation, backward compatibility được đánh giá và breaking change có plan.

## Handoff

Kết quả phải có contract diff, consumer list, compatibility verdict, example payload, test evidence và migration note nếu contract thay đổi.
