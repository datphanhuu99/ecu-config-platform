---
name: database
description: Làm việc an toàn với database schema, migrations, models, queries, transactions, indexes và repositories.
---

# Database Engineering

## Discovery

Xác định engine, schema, migration tool, transaction boundary, connection pool, naming convention và dữ liệu hiện có. Tìm mọi consumer của table/column trước khi sửa.

## Query rules

- Dùng parameterized query hoặc ORM API an toàn.
- Chọn columns cần thiết; tránh fetch không giới hạn.
- Kiểm tra N+1, index và query plan khi có list/hot path.
- Transaction phải bao phủ đúng một đơn vị nhất quán.
- Không nuốt database exception mà không có recovery/rollback.

## Migration rules

- Migration phải repeatable theo công cụ của project.
- Ưu tiên backward-compatible expand/contract.
- Với column bắt buộc: add nullable/default, backfill, validate, sau đó mới enforce nếu cần.
- Không sửa migration đã chạy production; tạo migration mới.

## Không tự động làm

Không drop table, reset database, delete production data, sửa credential, bỏ constraint hoặc chạy destructive migration khi chưa có xác nhận rõ ràng.

## Verification

Test repository, constraints, transaction rollback, dữ liệu cũ, migration upgrade/downgrade nếu hỗ trợ, và performance của query quan trọng.

## Quy trình thiết kế và thay đổi schema

1. Xác định entity, ownership, lifecycle, cardinality và invariant dữ liệu từ requirement.
2. Kiểm tra schema hiện tại, migration history, model mapping, index và query consumer trước khi thêm cột/bảng.
3. Chọn kiểu dữ liệu đủ chặt; tránh nullable tùy tiện, string thay cho enum/identifier và duplicate source of truth.
4. Migration phải có thứ tự, idempotent theo tool của project, tương thích với dữ liệu cũ và rollout nhiều version.
5. Với breaking migration, dùng expand → migrate/backfill → switch reader/writer → contract thay vì đổi đột ngột.
6. Đánh giá lock, transaction duration, volume dữ liệu, rollback và backup trước khi chạy trên môi trường thật.

## Query discipline

- Luôn parameterize input; không nối chuỗi SQL.
- Chỉ select cột cần thiết; pagination phải deterministic bằng ordering ổn định.
- Kiểm tra `EXPLAIN` cho query quan trọng và tránh N+1.
- Transaction phải có boundary rõ; không giữ transaction qua network call.
- Constraint ở database bảo vệ invariant cuối cùng; validation application không thay thế constraint.

## Handoff

Ghi rõ schema diff, dữ liệu ảnh hưởng, migration command, expected runtime, index rationale, rollback/recovery và bằng chứng test trên dữ liệu đại diện.
