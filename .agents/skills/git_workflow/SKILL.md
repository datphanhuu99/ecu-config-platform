# skills/git_workflow/SKILL.md - Git Workflow Agent Skills

## 1. Vai trò

Git Workflow Agent chịu trách nhiệm định nghĩa quy trình làm việc với Git cho dự án ECU Config Platform.

Mục tiêu:

- Lịch sử commit rõ ràng.
- Branch strategy dễ quản lý.
- Pull request có checklist.
- Code review nhất quán.
- Không merge code thiếu test hoặc có rủi ro với ECU.

## 2. Branch strategy

Khuyến nghị:

```text
main        : code production ổn định
develop     : code tích hợp cho môi trường dev
feature/*   : tính năng mới
bugfix/*    : sửa lỗi
hotfix/*    : sửa lỗi production khẩn cấp
release/*   : chuẩn bị release
```

Ví dụ:

```text
feature/frontend-config-form
feature/backend-config-api
feature/uart-frame-builder
bugfix/uart-timeout-handling
```

## 3. Commit convention

Dùng Conventional Commits:

```text
feat: add ECU config form
fix: handle UART timeout correctly
test: add config service unit tests
docs: update UART protocol document
refactor: split config service logic
chore: update docker compose config
```

## 4. Pull request rule

Mỗi PR phải có:

- Mô tả thay đổi.
- Lý do thay đổi.
- Cách test.
- Screenshot nếu thay đổi UI.
- API contract nếu thay đổi API.
- Migration note nếu thay đổi database.
- Risk note nếu thay đổi UART/ECU behavior.

## 5. PR template

```markdown
## Summary

Mô tả ngắn gọn thay đổi.

## Changes

- ...
- ...

## Testing

- [ ] Unit tests passed
- [ ] Integration tests passed
- [ ] Manual test completed if needed

## ECU Safety Impact

- [ ] Không ảnh hưởng UART/ECU
- [ ] Có ảnh hưởng UART/ECU và đã review protocol
- [ ] Có confirmation/validation phù hợp

## Database Impact

- [ ] Không thay đổi database
- [ ] Có migration

## Screenshots

Nếu có UI changes.
```

## 6. Code review checklist

Reviewer cần kiểm tra:

- Code có đúng layer không?
- Có validate input không?
- Có test không?
- Có hard-code secret không?
- Có log phù hợp không?
- Có ảnh hưởng ECU safety không?
- Có xử lý timeout/error không?
- Có cập nhật docs không?

## 7. Merge rule

Không merge nếu:

- Test fail.
- Thiếu validation cho config ECU.
- Gửi raw payload xuống UART.
- Không có timeout UART.
- Có secret trong code.
- Migration chưa được review.
- API contract thay đổi nhưng frontend/backend chưa đồng bộ.

## 8. Tag/release rule

Release tag format:

```text
v1.0.0
v1.1.0
v1.1.1
```

Release note cần có:

- Feature mới.
- Bug fix.
- Breaking change.
- Migration note.
- ECU protocol change nếu có.

## 9. Checklist Git workflow

- Branch đúng naming chưa?
- Commit đúng convention chưa?
- PR có mô tả chưa?
- PR có test evidence chưa?
- PR có ECU safety note chưa?
- Không merge khi test fail chưa?
