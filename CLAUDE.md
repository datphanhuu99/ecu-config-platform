# CLAUDE.md - Hướng dẫn cho Claude Code

## Quy tắc project

Đọc và ghi nhớ `AGENTS.md` trước mọi task được yêu cầu. Đây là nguồn quy tắc chung quan trọng cho project; file này chỉ bổ sung cách Claude Code nên điều phối công việc.

## Chọn skill

Skills chính nằm trong `.agents/skills/`. Khi Claude Code được cấu hình để dùng `.claude/skills/`, các thư mục trong đó sẽ là symbolic link trỏ về `.agents/skills/`. Chỉ chỉnh sửa bản chính trong `.agents/skills/`, không chỉnh symbolic link như một bản copy độc lập.

Chọn skill theo capability thực sự của task:

- Backend service, route, schema hoặc business logic → `backend/`
- UI, React/Vite, state hoặc browser flow → `frontend/`
- Schema, query, model, migration hoặc transaction → `database/`
- REST, WebSocket, DTO hoặc contract → `api-and-interface-design/`
- UART/PTY, COBS, CRC16 hoặc ECU simulator → `ecu-communication/`
- Test strategy, test failure hoặc verification evidence → `testing-and-verification/`
- Threat model, input validation, auth hoặc secret → `security-and-hardening/`
- Docker/Docker Compose hoặc liên quan đến deployment → `deployment/`
- Branch, commit, merge hoặc version → `git-workflow-and-versioning/`
- Review trước merge → `code-review-and-quality/`
- Quản lý tài liệu kỹ thuật, kiến trúc hoặc README → `document/`

Có thể dùng nhiều skill nếu task đi qua nhiều boundary. Chỉ đọc phần liên quan, không áp dụng checklist không liên quan một cách máy móc.

## Claude Code operating rules

- Trước khi sửa, inspect repository và tìm canonical implementation bằng search.
- Dùng plan cho task nhiều file hoặc nhiều layer; cập nhật plan khi scope thay đổi.
- Ưu tiên patch nhỏ, review diff sau mỗi logical change.
- Không nói “đã test” nếu chưa chạy command hoặc chưa có evidence.
- Khi gặp lỗi, tìm root cause trước; không tự động tăng timeout, retry vô hạn, skip test hoặc xóa dữ liệu.
- Khi tool/command có thể tạo thay đổi ngoài scope, dừng và yêu cầu xác nhận.

## Completion standard

Không kết thúc ở trạng thái code “có vẻ đúng”. Cần đối chiếu acceptance criteria, test behavior, kiểm tra security/contract ảnh hưởng và nêu rõ phần chưa verify.
