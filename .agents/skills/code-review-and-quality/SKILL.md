---
name: code-review-and-quality
description: Review thay đổi trước merge theo correctness, readability, architecture, security, performance và evidence verification.
---

# Code Review và Quality

## Tiêu chuẩn

Approve khi thay đổi đáp ứng requirement, cải thiện hoặc giữ code health, tuân thủ convention và không còn blocker. Không block chỉ vì khác style cá nhân.

## Quy tắc

- Không bao giờ tin tưởng dữ liệu từ client; phải xác thực và làm sạch tất cả dữ liệu bên ngoài
- Bắt buộc xác thực và phân quyền tại mọi ranh giới được bảo vệ
- Chỉ lưu trữ bí mật trong biến môi trường hoặc kho bảo mật
- Giới hạn CORS theo đúng origin, method và header cần thiết
- Không để lộ chi tiết triển khai nội bộ hoặc stack trace trong response
- Ghi log các sự kiện liên quan đến bảo mật nhưng không bao gồm dữ liệu nhạy cảm
- Kiểm tra quyền trước khi trả về dữ liệu hoặc tạo URL
- Áp dụng nguyên tắc đặc quyền tối thiểu cho service, credential và quyền truy cập storage

## Quy trình

### Bước 1: Hiểu context

- Đọc task/spec/acceptance criteria.
- Xác định behavior trước và sau thay đổi.
- Kiểm tra phạm vi và kích thước thay đổi.

### Bước 2: Đọc test trước

- Test có tồn tại không?
- Test behavior hay implementation detail?
- Có edge/error/regression case không?
- Test có thể fail nếu implementation sai không?

### Bước 3: Review sáu trục

- **Correctness:** contract, state, edge case, concurrency, error path.
- **Readability:** naming, control flow, duplication, dead code, abstraction.
- **Architecture:** boundary, dependency direction, coupling, feature leakage.
- **Security:** input, auth, secret, injection, external data.
- **Performance:** N+1, unbounded operation, blocking I/O, pagination, memory.
- **Documentation:** Tính đồng bộ của tài liệu. Bất kỳ thay đổi logic, kiến trúc, API hoặc workflow nào cũng BẮT BUỘC phải được cập nhật tương ứng vào tài liệu (`docs/`) và `README.md`. Hãy block (Request changes) nếu code thay đổi nhưng tài liệu bị bỏ quên hoặc làm sai lệch tài liệu hiện có.

### Bước 4: Đề xuất remedy

Không chỉ nói “phức tạp”; hãy đề xuất dispatcher, helper, module split, type boundary, canonical helper hoặc tách orchestration/business logic.

### Bước 5: Kiểm tra evidence

- Test và build đã chạy chưa?
- Manual/runtime verification có cần không?
- Dependency/lockfile diff có được review không?

## Severity

| Nhãn | Ý nghĩa |
|---|---|
| Không có nhãn | Required, phải xử lý trước merge |
| Critical | Block merge: security, data loss, broken behavior |
| Nit | Nhỏ, tùy chọn |
| Optional/Consider | Đề xuất, không bắt buộc |
| FYI | Chỉ cung cấp thông tin |

## Anti-pattern

- “LGTM” không có evidence.
- Chỉ kiểm tra test pass.
- Chôn lỗi thật dưới nhiều cosmetic nit.
- Chấp nhận “sửa sau” cho vấn đề đã biết.

## Verdict

```text
Approve — không còn Critical/Required và verification đủ.
Request changes — còn issue bắt buộc hoặc evidence chưa đủ.
```

## Clean Code review lens

Kiểm tra thêm: naming có nói đúng domain không; function có một responsibility không; abstraction có đang kiếm complexity không; duplication có cùng một source of truth không; error path có rõ không; type boundary có explicit không; comment có giải thích intent thay vì kể lại code không.

Review không được chỉ đề xuất style cá nhân. Finding phải có file/line hoặc behavior cụ thể, impact, severity và remediation. Ưu tiên correctness, security, data integrity, compatibility rồi mới đến readability và nit.

## Quản lý Bí mật

- Không commit secret, credential, API key, token hoặc local environment vào source control
- Sử dụng biến môi trường hoặc công cụ quản lý bí mật an toàn
- Tránh ghi log bí mật hoặc giá trị cấu hình nhạy cảm

## Approval gate

Chỉ approve khi requirement đã được đối chiếu, test/build evidence đủ cho scope, không còn Critical/Required chưa xử lý, và thay đổi cải thiện hoặc ít nhất không làm xấu architecture, security, performance hay maintainability, ĐỒNG THỜI tài liệu kỹ thuật đã được cập nhật đồng bộ với những thay đổi trong code.
