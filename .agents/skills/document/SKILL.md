---
name: document
description: Quy định rõ ràng và hướng dẫn chi tiết cách viết tài liệu kỹ thuật, kiến trúc (lưu tại docs/) cũng như cách dùng README.md cho tổng quan.
---

# Document

Skill này phân định rõ ranh giới, quy tắc và cung cấp hướng dẫn chi tiết cho việc tổ chức, viết và quản lý tài liệu trong dự án. Tài liệu tốt là tài liệu giúp lập trình viên (người) đọc không bị ngợp, và AI agent đọc có thể lấy đủ context để suy luận và code an toàn.

## 1. Tổ chức thư mục tài liệu

- **Thư mục `docs/`**: Nơi lưu trữ tập trung tài liệu chi tiết.
  - `docs/architecture/`: Chứa các tài liệu về kiến trúc hệ thống, sơ đồ khối, quyết định thiết kế (ADR - Architecture Decision Records).
  - `docs/api/`: Tài liệu về API contract, WebSocket payload, giao thức giao tiếp ECU.
- **Thư mục gốc và các module con (`README.md`)**: File `README.md` ở thư mục gốc dự án, cũng như bên trong các module con (như `backend/`, `frontend/`) **chỉ được dùng để mô tả tổng quát về hệ thống, mục đích của module, và cách thức triển khai (setup, build, run)**. KHÔNG viết chi tiết thiết kế kỹ thuật, logic nghiệp vụ vào README.

---

## 2. Nguyên tắc viết tài liệu cốt lõi (Core Principles)

- **Viết cho AI và Con người (AI & Human friendly)**: AI không có trực giác, nó cần Context (ngữ cảnh). Đừng chỉ mô tả "Làm thế nào (How)" hoặc "Cái gì (What)", hãy luôn bắt buộc giải thích **"Tại sao (Why)"** cho các quyết định kiến trúc, các trade-off.
- **Single Source of Truth (Nguồn chân lý duy nhất)**: Không lặp lại cùng một nội dung ở nhiều nơi (DRY). Nếu một quy tắc kiến trúc đã viết ở `docs/architecture/core.md`, các file khác chỉ được dẫn link (hyperlink) tới đó.
- **Trực quan và Rõ ràng**: Tích cực sử dụng danh sách (bullet points), bảng biểu (tables). Đặc biệt ưu tiên sử dụng sơ đồ **Mermaid** (chỉ dùng các chuẩn hỗ trợ chung như flowchart, sequenceDiagram, classDiagram) để mô tả các luồng dữ liệu phức tạp.
- **Ngôn ngữ dứt khoát**: Không dùng từ ngữ mơ hồ ("tạm thời", "chắc là", "có thể"). Nếu là giải pháp tạm thời/Technical debt, đánh dấu rõ ràng bằng blockquote: `> [!WARNING] TODO: [Lý do] [Ngày dự kiến fix]`.
- **Luôn dọn rác (No Stale Context)**: Code đổi -> Doc đổi. Nếu một tính năng bị thay đổi hoặc xóa bỏ, tài liệu kỹ thuật liên quan BẮT BUỘC phải được cập nhật, bị xóa hoặc gắn nhãn `> [!DEPRECATED]` ngay trong cùng một PR để tránh AI đọc lại sinh ra ảo giác (hallucination).

---

## 3. Hướng dẫn chi tiết cách viết từng loại tài liệu

### 3.1. Viết README.md (Tổng quan & Triển khai)
**Mục tiêu**: Giúp người mới (hoặc AI) vào repo/module biết ngay đây là gì và cách chạy nó lên.

**Cấu trúc bắt buộc**:
1. **Tiêu đề & Tóm tắt**: 1-2 câu giới thiệu ngắn gọn mục đích, chức năng cốt lõi của dự án/module.
2. **Prerequisites (Điều kiện tiên quyết)**: Yêu cầu về môi trường hệ thống (Node.js version, Python version, Docker, phần cứng...).
3. **Cấu trúc thư mục (Tùy chọn)**: Nếu module lớn, cung cấp một cây thư mục ngắn gọn (tree) giải thích trách nhiệm các folder chính.
4. **Setup & Installation**: Các lệnh cụ thể để cài đặt dependency (`npm install`, `pip install`, v.v.).
5. **Running / Scripts**: Hướng dẫn chính xác các lệnh để khởi chạy dev server, build production, chạy test.
6. **Configuration**: Các biến môi trường (`.env`) cơ bản cần thiết lập để chạy được (cung cấp `.env.example`, KHÔNG ghi secret thật).

### 3.2. Viết Tài liệu Kỹ thuật / Kiến trúc (Technical Docs tại `docs/`)
**Mục tiêu**: Giải thích cách hệ thống hoạt động bên dưới, các ràng buộc và quyết định thiết kế.

**Cấu trúc BẮT BUỘC**:
1. **System Boundaries (Ranh giới hệ thống)**: Nêu rõ module/component này làm gì và **KHÔNG** làm gì. Trách nhiệm của nó kết thúc ở đâu.
2. **Sequence Diagram (Sơ đồ tuần tự)**: Bắt buộc phải có sơ đồ Mermaid `sequenceDiagram` rõ ràng cho các luồng nghiệp vụ chính. Việc này giúp người đọc (và AI) ngay lập tức hình dung được chuỗi tương tác (ví dụ: Frontend -> Backend -> UART -> ECU).
3. **API Documentation (Tài liệu API)**: Bất kỳ API nào được tạo ra (HTTP REST, WebSocket, RPC, v.v.) BẮT BUỘC phải được ghi lại hợp đồng (Contract).
   - Tài liệu API phải bao gồm: Endpoint, HTTP Method, cấu trúc Payload (Request/Response), và các mã lỗi (Error Codes) có thể xảy ra.
   - Khuyến khích tham chiếu tới file OpenAPI/Swagger tự sinh nếu có, nhưng những API nghiệp vụ phức tạp phải có doc giải thích bằng lời.
4. **Design Decisions (Quyết định thiết kế)**: Ghi chú lại lý do chọn công nghệ, pattern, hoặc cơ sở dữ liệu.
   - *Ví dụ: "Chọn lưu trữ log dạng file JSON xoay vòng thay vì chèn vào SQLite nhằm tránh nghẽn I/O khi tần suất ghi > 1000 lines/sec."*
5. **Error Handling & Retry Rules**: Cụ thể hóa hệ thống sẽ phản ứng thế nào khi mất kết nối, lỗi timeout, giới hạn quyền.
