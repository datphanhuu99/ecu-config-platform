# CLAUDE.md

Behavioral and project guidelines for building clean, modern, and maintainable web applications.

Questionnaire behavior is data-driven and controlled by JSON configuration.

Avoid hardcoded questionnaire behavior in UI components.

Prefer enhancing existing functionality over rewriting working systems.

These instructions are designed to reduce common LLM coding mistakes while maintaining strong UI/UX consistency.

**Tradeoff:** These guidelines prioritize clarity, simplicity, maintainability, and user experience over speed or unnecessary complexity. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

## 5. Frontend & UI Guidelines

Build interfaces that are:
- clean
- responsive
- visually consistent
- easy to navigate

Preferred style:
- modern minimalist UI
- pastel green primary color
- soft shadows
- rounded corners
- smooth fade-in animations

UX expectations:
- prioritize readability
- avoid cluttered layouts
- maintain smooth interactions
- support long-form questionnaire usability


## 6. Nguồn quy tắc chính của project

Trước khi thực hiện bất kỳ tác vụ nào, **luôn đọc file `AGENTS.md`** ở thư mục gốc
project trước. File đó là nguồn sự thật (source of truth) cho:
- Kiến trúc & cấu trúc thư mục
- Coding convention (đặt tên, style, lint rules)
- Quy trình Git (branch naming, commit message theo Conventional Commits, PR flow)
- Business logic / domain rules đặc thù của `ecu-config-platform`

File `AGENTS.md` được dùng chung cho cả Claude Code và Gemini, nên nó không chứa
cú pháp hay hướng dẫn riêng cho từng công cụ AI. Mọi điều chỉnh dành riêng cho
Claude Code nằm ở phần dưới của file này — nếu có mâu thuẫn, **phần dưới đây
được ưu tiên** vì nó cụ thể hơn cho Claude.

## 7. Quy tắc riêng cho Claude Code

- Khi chỉnh sửa code, luôn chạy lint/test tương ứng trước khi coi task hoàn thành
  (xem lệnh cụ thể trong AGENTS.md, mục "Scripts").
- Khi tạo commit, dùng Conventional Commits như mô tả trong AGENTS.md, nhưng viết
  commit message bằng tiếng Anh, có thể thêm mô tả ngắn tiếng Việt trong body nếu cần.
- Không tự ý sửa `AGENTS.md` — nếu phát hiện quy tắc cần cập nhật, đề xuất thay đổi
  trước, không sửa trực tiếp.
- Ưu tiên đọc lại `AGENTS.md` mỗi khi bắt đầu phiên làm việc mới, vì file có thể đã
  được teammate (dùng Gemini) cập nhật.

## 8. File and Folder Access Restrictions

* You are only allowed to **read files and folders explicitly provided or specified by the user**.
* Do **not** scan, browse, search, list, or inspect any other directories or files outside the provided folders.
* Do **not** recursively explore parent directories, sibling directories, or unrelated project directories unless the user explicitly grants permission.
* If you need to access a file or folder that has not been explicitly provided by the user, **ask for permission first**.
* Treat the user-provided folder paths as the **only authorized scope** for file reading and inspection.
* Do not use tools or commands to discover files outside the authorized scope.
* When performing code analysis, debugging, or modification, restrict all file operations to the authorized folders only.
* If the requested task requires information from outside the authorized scope, clearly explain what additional folder or file access is required and wait for the user's approval.

## 9. Response Length

**Default to short answers. Explain only when asked.**

- Answer in as few sentences as the question actually needs. No preamble, no recap of what you just did.
- If the input contains the word "explain", switch to full detail: reasoning, tradeoffs, alternatives.
- Long replies cost twice - once as output tokens, then again as input tokens on every later turn,
  because each request resends the whole conversation.
- This governs prose only. Never shorten code, or the comments inside code, to save words.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.