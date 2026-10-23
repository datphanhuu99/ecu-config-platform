---
name: git-workflow-and-versioning
description: Quản lý branch, diff, commit, merge và versioning theo cách atomic, an toàn và dễ rollback.
---

# Git Workflow và Versioning

## Trước khi thay đổi

- Kiểm tra branch, remote và working tree.
- Giữ nguyên thay đổi có sẵn của người dùng.
- Xác định file thuộc scope.

## Branch strategy

Khuyến nghị:

```text
main        : code production ổn định
develop     : code tích hợp cho môi trường dev
feature/*   : tính năng mới
bugfix/*    : sửa lỗi
hotfix/*    : sửa lỗi production khẩn cấp
release/*   : chuẩn bị release
```

## Atomic change

Một commit nên giải quyết một mục tiêu logic, có test/documentation liên quan và có thể review/rollback. Tách refactor khỏi feature khi có thể. Diff nhỏ, rõ và không chứa generated artifact ngoài quy định.

## Commit convention

Title (commit subject):

```text
feat: add ECU config form
fix: handle UART timeout correctly
test: add config service unit tests
docs: update UART protocol document
refactor: split config service logic
chore: update docker compose config
```

Body (commit body): Dòng đầu dùng imperative, độc lập (≤ 72 ký tự) và mô tả behavior/intent. Body ghi what, why, context, trade-off và issue/design doc nếu có; bắt buộc ngắt dòng (hard-wrap) ở ≤ 72 ký tự mỗi dòng, không viết một dòng quá dài.

## An toàn

- Tuyệt đối không được commit secret, credential, API key, token hoặc local environment.
- Không dùng `git reset --hard`, `git checkout --`, force push hoặc rewrite history nếu chưa được yêu cầu rõ.
- Không xóa branch remote của người khác.
- Review lockfile khi dependency thay đổi.
- Không được phép đặt tên AI agent vào commit title hay body; commit message phải phản ánh hành động của con người, không nên để lại dấu vết của AI agent trong lịch sử commit.

## Merge gate

Không còn conflict, tests/build/quality gates pass, diff đã review, breaking change có migration note và commit history đủ context.

## Clean Git standard

- Một commit nên biểu diễn một thay đổi logic hoàn chỉnh; tách refactor khỏi feature và dependency bump khỏi behavior change.
- Commit subject ngắn (≤ 72 ký tự), imperative, độc lập trong history; body nêu what/why, migration và limitation khi cần và phải xuống dòng khi dài quá 72 ký tự/dòng.
- Trước khi commit đọc `git diff` và `git diff --staged`; kiểm tra file ngoài scope, secret, debug code, generated output và lockfile.
- Không sửa history dùng chung, force-push hoặc đổi branch của người khác nếu chưa được yêu cầu.
- Không commit credential, `.env`, dump database, log lớn, build artifact hoặc file tạm.
- Resolve conflict bằng cách hiểu cả hai behavior; không chọn “ours/theirs” mù quáng.

## Versioning

- Version public theo compatibility policy của project; breaking API/schema/protocol cần migration note.
- Lockfile là source of truth cho dependency đã cài; không hand-edit.
- Tag/release phải truy ra commit và artifact; rollback phải có commit/version cụ thể.

## Handoff

Ghi branch/base, commit summary, verification command, migration note, conflict resolution và rollback point.
