---
name: backend
description: Phát triển và bảo trì backend của ecu-config-platform, bao gồm FastAPI routes, schemas, services, repositories, business logic và integration.
---

# Backend Engineering

## Discover trước khi code

Đọc `README`, `AGENTS.md`, package config, application entry point, routes, schemas, services, repositories, models, config và test. Xác định framework/version, async model, dependency injection, database và external integrations.

## Layer responsibility

```text
HTTP route → validation/auth (nếu có) → service/domain → repository/integration → response mapping
```

- Route không chứa business logic phức tạp.
- Service điều phối use case và domain rules.
- Repository quản lý persistence.
- Adapter che giấu chi tiết của database, ECU hoặc AI provider.
- Không đưa feature-specific logic vào shared module.

## Implementation rules

- Tìm pattern tương tự trước khi tạo abstraction mới.
- Giữ naming, error format, logging và async pattern nhất quán.
- Validate boundary input bằng schema hiện có.
- Không expose ORM/entity trực tiếp nếu API cần public schema.
- Không thay đổi behavior không liên quan.

## Error handling

Phân biệt validation, authentication, authorization, not-found, conflict, timeout, dependency failure và internal error. Không trả stack trace hoặc secret cho client; log đủ context nhưng đã redact sensitive data.

## Completion gate

Có test cho behavior mới và error path; API contract không bị phá vỡ; lint/type check/build phù hợp đã pass; diff không có secret hoặc file ngoài scope.

## Quy trình triển khai chi tiết

1. Đọc `AGENTS.md`, `README.md`, cấu trúc `backend/`, test hiện có và configuration trước khi sửa.
2. Xác định module sở hữu behavior. Route chỉ orchestration; validation ở schema/boundary; business rule ở service/domain; persistence ở repository.
3. Viết hoặc cập nhật test cho behavior và error path trước khi thay đổi implementation nếu task có nhiều nhánh.
4. Thực hiện thay đổi nhỏ theo vertical slice: schema → service → repository/integration → route → test.
5. Kiểm tra dependency direction, transaction boundary, timeout, retry và khả năng hủy request.
6. Chạy test mục tiêu, test liên quan, lint/type check và build; ghi lại command cùng kết quả.

## Các invariant cần bảo vệ

- Không đặt business logic quan trọng trong route handler hoặc serializer.
- Không nuốt exception bằng `except Exception` rồi trả success giả.
- Không dùng global mutable state cho dữ liệu theo request hoặc theo user.
- Dependency bên ngoài phải có timeout, lỗi có thể quan sát và response không làm lộ nội bộ.
- Config bắt buộc phải fail fast; không dùng giá trị mặc định nguy hiểm để che thiếu biến môi trường.
- Async code không được gọi blocking I/O trên event loop; background task phải có lifecycle rõ ràng.

## Handoff

Kết quả cuối cần nêu: file đã đổi, behavior mới, contract bị ảnh hưởng, migration/config cần thiết, command verification, known limitation và bước rollback nếu có.
