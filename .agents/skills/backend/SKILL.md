# skills/backend/SKILL.md - Backend Agent Skills

## 1. Vai trò

Backend Agent chịu trách nhiệm xây dựng backend Python cho hệ thống config ECU.

Backend phải:

- Cung cấp RESTful API cho frontend.
- Validate request bằng schema rõ ràng.
- Xử lý business logic config ECU.
- Giao tiếp database PostgreSQL.
- Giao tiếp ECU qua UART thông qua module riêng.
- Ghi log và audit trail.
- Xử lý lỗi an toàn.
- Cung cấp test case.

## 2. Công nghệ chuẩn

- Python 3.11+.
- FastAPI.
- Pydantic.
- SQLAlchemy hoặc SQLModel.
- Alembic.
- pyserial.
- pytest.
- ruff/black/mypy được khuyến nghị.

## 3. Cấu trúc backend

```text
backend/
├── Dockerfile
├── pyproject.toml
├── alembic.ini
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── logging.py
│   │   └── exceptions.py
│   ├── api/
│   │   └── v1/
│   │       ├── routes/
│   │       └── router.py
│   ├── schemas/
│   ├── models/
│   ├── repositories/
│   ├── services/
│   ├── ecu/
│   └── db/
└── tests/
    ├── unit/
    ├── integration/
    └── fixtures/
```

## 4. Quy tắc phân layer

### API layer

- Chỉ nhận request.
- Gọi service.
- Trả response.
- Không chứa business logic phức tạp.
- Không gọi trực tiếp UART hoặc database nếu không qua service/repository.

### Service layer

- Chứa business logic.
- Điều phối repository và ECU communication.
- Quản lý transaction nghiệp vụ.
- Mapping lỗi domain.

### Repository layer

- Chứa query database.
- Không chứa logic gửi UART.
- Không xử lý HTTP.

### ECU layer

- Chứa UART client.
- Chứa protocol builder/parser.
- Chứa checksum/CRC.
- Không xử lý HTTP request.

## 5. Quy tắc config backend

Tất cả cấu hình phải lấy từ biến môi trường:

- DATABASE_URL.
- UART_PORT.
- UART_BAUDRATE.
- UART_TIMEOUT_MS.
- API_CORS_ORIGINS.
- LOG_LEVEL.

Không hard-code:

- DB password.
- Serial port.
- Secret key.
- ECU command nguy hiểm.

## 6. Quy tắc schema

Mọi API request/response phải có Pydantic schema.

Ví dụ:

```py
class ConfigureEcuRequest(BaseModel):
    ecu_id: str
    profile_name: str
    parameters: list[EcuParameter]

class ConfigureEcuResponse(BaseModel):
    success: bool
    transaction_id: str
    status: Literal['SUCCESS', 'FAILED', 'TIMEOUT']
    message: str
```

## 7. Quy tắc service

Service phải có input/output rõ ràng.

Ví dụ service flow:

```text
ConfigService.configure_ecu(request)
  ↓
validate business rules
  ↓
create config history PENDING
  ↓
build UART frame
  ↓
send frame through UartClient
  ↓
parse response
  ↓
update config history
  ↓
return response DTO
```

## 8. Quy tắc exception

Phải có custom exception cho domain:

- ValidationException.
- EcuConnectionException.
- UartTimeoutException.
- EcuNegativeAckException.
- ChecksumException.
- DatabaseException.

Không return lỗi raw từ pyserial hoặc SQLAlchemy trực tiếp ra frontend.

## 9. Quy tắc logging

Backend phải dùng structured logging.

Log nên có:

- request_id.
- transaction_id.
- ecu_id.
- command_type.
- status.
- duration_ms.
- error_code.

## 10. Quy tắc dependency injection

FastAPI dependency nên được dùng cho:

- DB session.
- Current user nếu có authentication.
- Service instance.
- UART client nếu cần mock khi test.

## 11. Checklist backend

- Route có schema chưa?
- Service có tách riêng chưa?
- Repository có tách riêng chưa?
- Không gọi UART trực tiếp từ route chưa?
- Có exception mapping chưa?
- Có logging chưa?
- Có test unit/integration chưa?
- Có config bằng env chưa?
