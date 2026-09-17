---
name: testing-and-verification
description: Thiết kế test strategy và cung cấp bằng chứng rằng thay đổi trong project hoạt động đúng.
---

# Testing và Verification

## Discover stack

Đọc package config, test config, Makefile, Docker, CI và README để tìm command chính thức. Không tự giả định `npm test`, `pytest` hoặc command khác nếu repository có convention riêng.

## Test pyramid

- Unit: pure logic, parser, validation, mapping.
- Integration: service, repository, database và external adapter.
- Contract/API: request, response, error và compatibility.
- End-to-end/runtime: flow quan trọng giữa frontend, backend, ECU hoặc provider.

## Quy trình TDD

1. Viết test mô tả behavior hoặc reproduce bug.
2. Chạy test và xác nhận RED khi phù hợp.
3. Implement tối thiểu để GREEN.
4. Refactor khi test vẫn pass.
5. Chạy focused test rồi full suite.

## Quy tắc

- Bug fix phải có regression test.
- Test edge/error path, không chỉ happy path.
- Không xóa hoặc làm yếu test để đạt GREEN.
- Mock ở boundary, không mock toàn bộ logic cần kiểm tra.

## Evidence

Ghi command, kết quả, test chưa chạy và lý do; bổ sung build, lint, type check và manual/runtime verification khi cần.

## Test pyramid

- Unit test: pure logic, parser, validator, mapper và business rule.
- Integration test: repository, database transaction, API routing, real serialization và protocol boundary.
- Contract test: request/response hoặc message schema giữa producer và consumer.
- End-to-end test: user flow quan trọng, chỉ dùng cho số lượng scenario giới hạn.
- Regression test: mọi bug đã sửa phải có test tái hiện lỗi trước khi fix.

## Quy tắc test tốt

- Tên test mô tả behavior và outcome, không mô tả implementation detail.
- Mỗi test nên có arrange/act/assert rõ ràng và failure message hữu ích.
- Mock boundary bên ngoài; không mock toàn bộ module đang cần kiểm tra.
- Test deterministic: kiểm soát clock, random, network, concurrency và fixture cleanup.
- Khi test fail, xác định failure thật trước khi sửa test; không nới assertion để làm GREEN.

## Verification report

Báo cáo scope, command, pass/fail, test bị bỏ qua, environment, manual evidence, flaky test và residual risk. “Chưa chạy” phải được ghi rõ, không mô tả như đã verified.
