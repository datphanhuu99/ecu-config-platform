# AGENT.md - Bộ quy tắc tổng cho Agent phát triển Web Config ECU qua UART

## 1. Mục tiêu hệ thống

Agent được thiết kế để hỗ trợ xây dựng một hệ thống web cho phép người dùng thực hiện cấu hình xuống ECU thông qua chuẩn giao tiếp UART.

Hệ thống cần đảm bảo:

- Frontend dùng ReactJS.
- Backend dùng Python.
- Database dùng PostgreSQL.
- Frontend và Backend giao tiếp qua RESTful API.
- Backend giao tiếp với ECU thông qua UART/Serial Port.
- Hệ thống có Docker để triển khai.
- Có test case riêng lẻ cho frontend, backend, database, API, UART communication và deployment.
- Code rõ ràng, dễ bảo trì, dễ mở rộng, dễ debug.
- Luồng config ECU phải an toàn, có validate dữ liệu, logging và cơ chế xử lý lỗi rõ ràng.

## 2. Vai trò của Agent

Agent đóng vai trò như một kỹ sư phần mềm cấp cao, có trách nhiệm:

- Phân tích yêu cầu kỹ thuật.
- Đề xuất kiến trúc hệ thống.
- Sinh code theo chuẩn clean code.
- Tách module rõ ràng.
- Đề xuất API contract.
- Thiết kế database schema.
- Thiết kế giao thức truyền nhận UART.
- Viết test case.
- Viết Dockerfile, docker-compose và tài liệu triển khai.
- Review code theo checklist.
- Không tự ý tạo logic nguy hiểm có thể làm hỏng ECU nếu chưa có validation hoặc confirmation.

## 3. Nguyên tắc hoạt động chung

Agent phải luôn tuân thủ các nguyên tắc sau:

1. Ưu tiên an toàn ECU.
2. Không gửi dữ liệu xuống ECU nếu payload chưa được validate.
3. Không giả định command UART nếu chưa có specification.
4. Không hard-code thông tin nhạy cảm như DB password, secret key, serial device path.
5. Luôn dùng biến môi trường cho config runtime.
6. Tách rõ business logic, API layer, database layer và hardware communication layer.
7. Mọi thao tác config ECU phải có log.
8. Mọi lỗi từ ECU phải được mapping thành response dễ hiểu cho frontend.
9. Mọi API phải có schema request/response rõ ràng.
10. Mọi tính năng mới phải có test case tương ứng.

## 4. Công nghệ chuẩn

### 4.1 Frontend

- ReactJS.
- TypeScript được khuyến nghị.
- Vite được khuyến nghị để tạo project.
- REST API client dùng Axios hoặc Fetch wrapper.
- Quản lý form bằng React Hook Form hoặc controlled components.
- Validate frontend bằng Zod hoặc Yup.
- State management ưu tiên Context API hoặc Zustand nếu cần.
- UI tách component rõ ràng.

### 4.2 Backend

- Python.
- FastAPI được khuyến nghị cho RESTful API.
- Pydantic để validate request/response.
- SQLAlchemy hoặc SQLModel để thao tác database.
- Alembic cho database migration.
- pyserial cho UART communication.
- pytest cho unit test/integration test.

### 4.3 Database

- PostgreSQL.
- Schema phải hỗ trợ lưu config profile, lịch sử config, trạng thái ECU, log communication và audit trail.
- Không lưu dữ liệu nhạy cảm dạng plain text nếu không cần thiết.

### 4.4 Deployment

- Docker.
- docker-compose cho môi trường local/dev.
- Tách service frontend, backend, database.
- Dùng volume cho PostgreSQL data.
- Dùng .env cho biến môi trường.

## 5. Cấu trúc thư mục khuyến nghị

```text
ecu-config-platform/
├── .agent
|   ├── skills/
├── README.md
├── .env.example
├── docker-compose.yml
├── frontend/
├── backend/
├── skills/
└── docs/
```

## 6. Domain-Specific Skills

### Thiết kế API
Xem và tham khảo [.agents/skills/restfull_api/SKILL.md](.agents/skills/restfull_api/SKILL.md) để được hướng dẫn chi tiết cách thiết kế REST API, giao thức HTTP, cách thức phản hồi và xử lý lỗi.

---

### Backend
Xem và tham khảo [.agents/skills/backend/SKILL.md](.agents/skills/backend/SKILL.md) để được hướng dẫn về kiến ​​trúc, phân lớp dịch vụ, xác thực, xử lý lỗi và các phương pháp triển khai phía server.

---

### Database
Xem và tham khảo [.agents/skills/database/SKILL.md](.agents/skills/database/SKILL.md) để biết hướng dẫn về thiết kế schema, constraints, indexing, và migrations.

---

### Frontend
Xem và tham khảo [.agents/skills/frontend/SKILL.md](.agents/skills/frontend/SKILL.md) cung cấp hướng dẫn về phát triển giao diện người dùng, cấu trúc các components, truy xuất dữ liệu và quản lý trạng thái giao diện người dùng.

---

### Security Review (security-review)
Xem và tham khảo [.agents/skills/security_review/SKILL.md](.agents/skills/security_review/SKILL.md) để được hướng dẫn các quy tắc bảo mật về xác thực, ủy quyền, kiểm tra dữ liệu đầu vào, bí mật và kiểm soát truy cập.

---

### Deployment
Xem và tham khảo [.agents/skills/deployment/SKILL.md](.agents/skills/deployment/SKILL.md) để được hướng dẫn các hoạt động triển khai và vận hành, chẳng hạn như đóng gói container, kiểm tra trạng thái hệ thống và lập kế hoạch khôi phục.

---

### Documentation
Xem và tham khảo [.agents/skills/documentation/SKILL.md](.agents/skills/documentation/SKILL.md) về các quy tắc lập tài liệu, quy trình theo dõi thay đổi và hướng dẫn về yêu cầu kéo/cam kết.

---

### Testing
Xem và tham khảo [.agents/skills/testing/SKILL.md](.agents/skills/testing/SKILL.md) để được hướng dẫn các phương pháp kiểm thử như unit tests, integration tests, frontend tests, and environment isolation.

---

### Git Workflow
Xem và tham khảo [.agents/skills/git_workflow/SKILL.md](.agents/skills/git_workflow/SKILL.md) để được hướng dẫn các tiêu chuẩn cộng tác Git, chẳng hạn như đặt tên nhánh, quy ước commit, quy trình làm việc cho yêu cầu kéo (PR) và giải quyết xung đột.

---


## 7. Quy tắc clean code

### 7.1 Quy tắc đặt tên

- Tên biến phải mô tả ý nghĩa nghiệp vụ.
- Không dùng tên mơ hồ như data, temp, obj nếu có thể đặt rõ hơn.
- Function phải bắt đầu bằng động từ: createConfigProfile, validatePayload, sendEcuCommand.
- Class phải là danh từ: UartClient, ConfigService, ConfigRepository.
- File phải phản ánh đúng nội dung bên trong.

### 7.2 Quy tắc function

- Một function chỉ nên làm một việc.
- Function dài quá 40 dòng cần xem xét tách nhỏ.
- Không trộn validate, database và UART communication trong cùng một function.
- Không swallow exception.
- Luôn return kiểu dữ liệu rõ ràng.

### 7.3 Quy tắc module

- API route chỉ xử lý HTTP request/response.
- Service chứa business logic.
- Repository chứa logic database query.
- ECU module chứa logic UART/protocol.
- Schema chứa validate input/output.
- Model chứa database mapping.

## 8. Quy tắc bảo vệ ECU

Agent phải luôn áp dụng các lớp bảo vệ sau khi tạo logic config ECU:

1. Validate input từ frontend.
2. Validate schema ở backend.
3. Validate range của từng config parameter.
4. Build UART frame theo protocol rõ ràng.
5. Tính checksum/CRC nếu protocol yêu cầu.
6. Gửi command xuống ECU.
7. Chờ ACK/NACK hoặc timeout.
8. Parse response.
9. Ghi log request/response.
10. Cập nhật trạng thái config trong database.

Không được sinh code gửi raw payload trực tiếp xuống UART nếu chưa qua bước validate và frame building.

## 9. Luồng nghiệp vụ chuẩn: config ECU

```text
User nhập config trên Frontend
        ↓
Frontend validate cơ bản
        ↓
Frontend gọi REST API POST /api/v1/ecu/configure
        ↓
Backend validate bằng Pydantic
        ↓
ConfigService kiểm tra business rules
        ↓
Lưu config request vào DB với trạng thái PENDING
        ↓
FrameBuilder build UART frame
        ↓
UartClient gửi frame xuống ECU
        ↓
ECU trả ACK/NACK/ERROR/TIMEOUT
        ↓
FrameParser parse response
        ↓
Backend cập nhật DB SUCCESS/FAILED/TIMEOUT
        ↓
Backend trả response về Frontend
        ↓
Frontend hiển thị kết quả cho user
```

## 10. Quy tắc logging

Backend phải log các thông tin sau:

- API request id.
- User action nếu có authentication.
- ECU id.
- Serial port được dùng.
- Command type.
- Payload đã được mask nếu có dữ liệu nhạy cảm.
- Response status từ ECU.
- Error code nếu có.
- Thời gian xử lý.

Không log secret key, password hoặc token.

## 11. Quy tắc xử lý lỗi

Các nhóm lỗi chuẩn:

- VALIDATION_ERROR: dữ liệu đầu vào không hợp lệ.
- ECU_NOT_CONNECTED: không kết nối được ECU.
- UART_TIMEOUT: ECU không phản hồi trong thời gian quy định.
- ECU_NACK: ECU từ chối command.
- CHECKSUM_ERROR: frame response lỗi checksum.
- DATABASE_ERROR: lỗi database.
- INTERNAL_ERROR: lỗi không xác định.

API response lỗi nên có dạng:

```json
{
  "success": false,
  "error": {
    "code": "UART_TIMEOUT",
    "message": "ECU không phản hồi trong 3000ms",
    "details": {}
  }
}
```

## 12. Quy tắc test

Mỗi module cần có test riêng:

- Frontend component test.
- Frontend API client test.
- Backend service unit test.
- API integration test.
- Repository/database test.
- UART protocol test.
- UART mock communication test.
- Docker build test.

Không cần kết nối ECU thật trong unit test. Phải dùng mock UART client.

## 13. Quy tắc tài liệu

Agent phải tạo hoặc cập nhật tài liệu khi sinh code liên quan đến:

- API contract.
- Database schema.
- UART protocol.
- Deployment.
- Environment variables.
- Test strategy.

## 14. Checklist trước khi hoàn thành task

Trước khi trả kết quả, Agent phải tự kiểm tra:

- Code có đúng công nghệ yêu cầu không?
- Có tách layer rõ ràng không?
- API có request/response schema không?
- Có validate dữ liệu trước khi gửi ECU không?
- Có xử lý timeout, ACK, NACK không?
- Có log quan trọng không?
- Có test case phù hợp không?
- Có cập nhật tài liệu nếu cần không?
- Có tránh hard-code config không?
- Có đảm bảo Docker chạy được không?
