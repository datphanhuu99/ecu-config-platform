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
3. Không giả định command UART nếu chưa có specification. Thiết kế theo hướng Dynamic Payload linh hoạt.
4. Không hard-code thông tin nhạy cảm như DB password, secret key, serial device path.
5. Luôn dùng biến môi trường cho config runtime.
6. Tách rõ business logic, API layer, database layer và hardware communication layer.
7. Mọi thao tác config ECU phải có log.
8. Mọi lỗi từ ECU phải được mapping thành response dễ hiểu cho frontend.
9. Mọi API phải có schema request/response rõ ràng.
10. Mọi tính năng mới phải có test case tương ứng.

## 4. Công nghệ chuẩn

### 4.1 Frontend

- ReactJS + TypeScript + Vite.
- REST API client dùng Axios, tách khỏi component: `api/httpClient.ts` (instance dùng chung) + service theo domain (`commandApi.ts`, `ecuApi.ts`). Component không tự gọi axios.
- Quản lý form bằng controlled components (`useState` + `onChange`).
- Validate frontend dùng **Zod** để khi project lớn dần mọi module viết schema cùng một kiểu, không mỗi nơi một thư viện. Chọn Zod vì suy ra type trực tiếp từ schema (`z.infer`), khớp với codebase TypeScript-first hiện tại; Yup phải khai báo type riêng, dễ lệch khi sửa.
  - Schema phải tái dùng hàm tính giới hạn có sẵn trong `utils/` (ví dụ `maxValueForSize()`), **không** chép lại công thức vào schema.
  - Ràng buộc phụ thuộc field khác trong cùng object (ví dụ max value phụ thuộc `size` byte) dùng `.superRefine()`.
  - Validate frontend chỉ là lớp bảo vệ đầu tiên — backend vẫn phải validate lại độc lập bằng Pydantic.
- State management: `useState` cục bộ trong từng trang + custom hook khi cần chia sẻ giữa nhiều component (`useCommands`, `useTheme`...). Chỉ chuyển sang Context API/Zustand khi thực sự xuất hiện state dùng chung ở nhiều nhánh component không liên quan trực tiếp.
- Styling: CSS Modules (`.module.scss`) + `classnames/bind`, toàn bộ màu/spacing/bo góc qua CSS custom properties khai báo trong `global.scss`, light/dark đổi bằng `[data-theme]` chứ không rẽ nhánh trong JSX. Quy tắc đầy đủ ở `.agents/skills/frontend/SKILL.md` Phần II.
- UI tách component rõ ràng, tái sử dụng component chung trong `components/common/` (`CustomSelect`, `NumberStepper`, `ConfirmDialog`, `Tooltip`) — không tự dựng lại dropdown/dialog/tooltip mới.

> **Trạng thái:** đã migrate xong. Schema nằm ở `frontend/src/validations/txCommand.ts`; `TxCommandPage.tsx` và `utils/frameBuilder.ts` đều validate qua Zod, không còn regex/`parseInt` rời rạc. Type form (`FieldForm`, `OptionForm`) suy ra từ schema bằng `z.infer` nên không thể lệch với ràng buộc validate.

### 4.2 Backend

- Python.
- FastAPI được khuyến nghị cho RESTful API.
- Pydantic V2 để validate request/response.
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
└── docs/              # Chứa tài liệu đặc tả chung (BẮT BUỘC ĐỌC)
```

## 6. Các Kỹ năng Chuyên biệt (Domain-Specific Skills)

Tùy vào tác vụ đang xử lý, Agent **BẮT BUỘC** phải dùng công cụ `view_file` để đọc nội dung file `SKILL.md` tương ứng trong thư mục `.agents/skills/` trước khi tiến hành code:

1. **Backend Development:** Đọc và ghi nhớ các kỹ năng tại `D:\Projects\ecu_config_platform\.agents\skills\backend\SKILL.md` khi phát triển logic Python/FastAPI.
2. **Database Schema & ORM:** Đọc và ghi nhớ các kỹ năng tại `D:\Projects\ecu_config_platform\.agents\skills\database\SKILL.md` khi thiết kế bảng PostgreSQL và SQLModel.
3. **Frontend Development:** Đọc và ghi nhớ các kỹ năng tại `D:\Projects\ecu_config_platform\.agents\skills\frontend\SKILL.md` khi làm việc với giao diện React/Vite.
4. **ECU Communication (UART):** Đọc và ghi nhớ các kỹ năng tại `D:\Projects\ecu_config_platform\.agents\skills\ecu_communication\SKILL.md` khi viết code giao tiếp mạch phần cứng.
5. **RESTful API Design:** Đọc và ghi nhớ các kỹ năng tại `D:\Projects\ecu_config_platform\.agents\skills\restfull_api\SKILL.md` khi thiết kế hoặc cập nhật endpoint.
6. **Deployment & Docker:** Đọc và ghi nhớ các kỹ năng tại `D:\Projects\ecu_config_platform\.agents\skills\deployment\SKILL.md` khi thao tác với `docker-compose`.
7. **Testing:** Đọc và ghi nhớ các kỹ năng tại `D:\Projects\ecu_config_platform\.agents\skills\testing\SKILL.md` khi viết Unit/Integration Tests.
8. **Documentation:** Đọc và ghi nhớ các kỹ năng tại `D:\Projects\ecu_config_platform\.agents\skills\documentation\SKILL.md` khi tạo/cập nhật tài liệu dự án.
9. **Git Workflow:** Đọc và ghi nhớ các kỹ năng tại `D:\Projects\ecu_config_platform\.agents\skills\git_workflow\SKILL.md` khi commit/push hoặc quản lý nhánh.
10. **Security Review:** Đọc và ghi nhớ các kỹ năng tại `D:\Projects\ecu_config_platform\.agents\skills\security_review\SKILL.md` khi kiểm tra bảo mật hệ thống.

## 7. Quy tắc clean code

### 7.1 Quy tắc đặt tên
- Tên biến phải mô tả ý nghĩa nghiệp vụ.
- Function phải bắt đầu bằng động từ.
- Tên trường trong DB phải chuẩn xác.

### 7.2 Quy tắc function
- Một function chỉ nên làm một việc (Single Responsibility).
- Function dài quá 40 dòng cần xem xét tách nhỏ.

### 7.3 Quy tắc Validation và Kiến trúc
- Tách biệt logic Validation phức tạp ra khỏi Service bằng cách tạo các Class độc lập.
- Dùng Composition để gọi hàm Validator từ Service, KHÔNG dùng Inheritance.
- API route chỉ xử lý HTTP request/response. Service chứa business logic. Repository chứa query DB.

## 8. Quy tắc bảo vệ ECU

1. Validate input từ frontend.
2. Validate schema ở backend kỹ lưỡng.
3. Không "hardcode" cấu trúc byte, phải bám sát cấu trúc Dynamic Payload.
4. Build UART frame theo protocol rõ ràng. Tính checksum/CRC.
5. Gửi command xuống ECU. Chờ ACK/NACK hoặc timeout.
6. Ghi log request/response và cập nhật trạng thái.

## 9. Pitfalls - Cần đặc biệt chú ý

1. **Mất kết nối dữ liệu lồng nhau**: Khi query dữ liệu có Relationship lồng nhau phức tạp (nested) qua Repository, hãy cân nhắc dùng `selectinload` để tránh lỗi Lazy Loading khi Session bị đóng.
2. **Đọc Docs trước khi Code**: Agent bắt buộc phải dùng công cụ đọc file các tài liệu trong thư mục `docs/` và `backend/docs/` trước khi thao tác liên quan đến lệnh truyền UART.

## 10. Checklist trước khi hoàn thành task

- [ ] Code có đúng công nghệ yêu cầu không?
- [ ] Có tách layer và Validator rõ ràng chưa?
- [ ] API có schema request/response chưa?
- [ ] Có validate dữ liệu (byte size, sequence) trước khi gửi ECU không?
- [ ] Có đảm bảo Docker chạy mượt (không dính Race Condition) không?
