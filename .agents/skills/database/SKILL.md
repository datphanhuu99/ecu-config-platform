# skills/database/SKILL.md - Database Agent Skills

## 1. Vai trò

Database Agent chịu trách nhiệm thiết kế và quản lý PostgreSQL schema cho hệ thống config ECU.

Database phải hỗ trợ:

- Quản lý ECU.
- Quản lý config profile.
- Lưu lịch sử config.
- Lưu log giao tiếp UART.
- Audit thao tác user.
- Truy xuất lịch sử để debug.

## 2. Công nghệ chuẩn

- PostgreSQL.
- SQLAlchemy/SQLModel.
- Alembic migration.
- pytest integration test.

## 3. Entity khuyến nghị

### 3.1 ecu_devices

Lưu thông tin ECU. Ví dụ:

```text
id UUID primary key
serial_number varchar unique
name varchar
model varchar
firmware_version varchar
status varchar
created_at timestamp
updated_at timestamp
```

### 3.2 config_profiles

Lưu profile cấu hình. Ví dụ:

```text
id UUID primary key
ecu_id UUID foreign key
name varchar
version integer
parameters jsonb
created_by varchar
created_at timestamp
updated_at timestamp
```

### 3.3 config_histories

Lưu lịch sử mỗi lần config. Ví dụ:

```text
id UUID primary key
transaction_id varchar unique
ecu_id UUID foreign key
profile_id UUID nullable
request_payload jsonb
status varchar
error_code varchar nullable
error_message text nullable
started_at timestamp
completed_at timestamp nullable
duration_ms integer nullable
created_by varchar nullable
```

### 3.4 communication_logs

Lưu log UART request/response. Ví dụ:

```text
id UUID primary key
transaction_id varchar
command_type varchar
request_frame text
response_frame text nullable
status varchar
error_code varchar nullable
created_at timestamp
```

### 3.5 audit_logs

Lưu audit hành động user. Ví dụ:

```text
id UUID primary key
user_id varchar nullable
action varchar
resource_type varchar
resource_id varchar nullable
metadata jsonb
created_at timestamp
```

## 4. Quy tắc schema

- Dùng UUID cho primary key.
- Dùng timestamp timezone-aware nếu có thể.
- JSONB dùng cho parameter động.
- Các trạng thái nên dùng enum hoặc constant thống nhất.
- Tạo index cho transaction_id, ecu_id, created_at.
- Không xóa cứng lịch sử config; ưu tiên soft delete nếu cần.

## 5. Quy tắc migration

- Mọi thay đổi schema phải có Alembic migration.
- Migration phải có upgrade và downgrade.
- Không chỉnh database thủ công ngoài migration.
- Không đổi tên cột hoặc xóa cột nếu chưa có plan migrate data.

## 6. Quy tắc repository

Repository chỉ xử lý database query.

Ví dụ:

```py
class ConfigHistoryRepository:
    def create_pending(self, payload: CreateConfigHistory) -> ConfigHistory:
        ...

    def mark_success(self, transaction_id: str, response: dict) -> ConfigHistory:
        ...

    def mark_failed(self, transaction_id: str, error_code: str, error_message: str) -> ConfigHistory:
        ...
```

## 7. Quy tắc transaction

- Tạo record PENDING trước khi gửi UART.
- Sau khi ECU phản hồi, update SUCCESS/FAILED/TIMEOUT.
- Nếu database lỗi sau khi gửi ECU, phải log rõ để điều tra.
- Không giữ DB transaction mở trong toàn bộ thời gian chờ UART nếu timeout dài.

## 8. Test database

Cần có test cho:

- Create ECU device.
- Create config profile.
- Create config history PENDING.
- Update SUCCESS.
- Update FAILED.
- Query history theo ECU.
- Migration chạy được.

## 9. Checklist database

- Có schema đủ cho lịch sử và audit chưa?
- Có index chưa?
- Có migration chưa?
- Có repository test chưa?
- Có tránh xóa dữ liệu quan trọng chưa?
- Có JSONB cho parameters động chưa?
