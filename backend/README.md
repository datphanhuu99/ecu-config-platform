# ECU Configurator - Backend

Dịch vụ Backend (FastAPI) cho nền tảng ECU Configurator. Quản lý cấu hình giao tiếp, cung cấp REST API, thực hiện kết nối vật lý với các thiết bị qua cổng Serial/UART và đẩy luồng dữ liệu thời gian thực thông qua WebSocket.

## 1. Điều kiện tiên quyết (Prerequisites)
- Python 3.11 trở lên.
- PostgreSQL 15 (có thể chạy local hoặc qua Docker).
- (Tuỳ chọn) `socat` hoặc công cụ tạo cổng PTY ảo nếu đang phát triển không có board mạch thật.

## 2. Cấu trúc thư mục chính
```text
backend/
├── alembic/                # Database schema migrations (Alembic)
├── alembic.ini             # Cấu hình Alembic
├── app/
│   ├── api/v1/routes/      # Route HTTP (REST) và WebSocket, chỉ nhận/trả request
│   ├── core/               # Settings (config.py), logging, exception nghiệp vụ (exceptions.py)
│   ├── db/                 # Engine và session PostgreSQL
│   ├── models/             # SQLModel (bảng DB) và enum
│   ├── schemas/            # DTO Pydantic cho request/response
│   ├── validators/         # Rule validate nghiệp vụ, raise exception từ core/exceptions.py
│   ├── repositories/       # Truy vấn DB (get/save/delete), không chứa nghiệp vụ
│   ├── services/
│   │   ├── commands/       # TX/RX command service, rx_registry cache, command_tree_builder
│   │   ├── ecu/            # EcuService (gửi lệnh, kết nối UART)
│   │   └── sync/           # Export/Import ZIP
│   ├── ecu_traffic/  # Hạ tầng giao tiếp ECU: transport (UART), protocol (COBS/CRC16), streaming (log, WebSocket)
│   ├── loggers/            # Ghi log RX/TX xoay vòng ra file phục vụ debug (traffic_file_logger.py)
│   ├── utils/              # Helper dùng chung không phụ thuộc domain (nested_sync.py)
│   └── main.py             # Entry point FastAPI, handler lỗi, lifespan
├── tests/
│   ├── unit/               # Unit test không cần DB hay phần cứng
│   └── integration/        # Test tích hợp API và WebSocket (SQLite in-memory)
└── requirements.txt        # Các dependency
```

Luồng phụ thuộc: `api → services → repositories → models`; `services` dùng `ecu_traffic` cho phần giao tiếp ECU.

## 3. Setup & Installation
Chạy các lệnh sau tại thư mục `backend/`:

```bash
# Tạo môi trường ảo (Virtual Environment)
python -m venv venv

# Kích hoạt môi trường
# Trên Windows:
.\venv\Scripts\activate
# Trên macOS/Linux:
source venv/bin/activate

# Cài đặt dependency
pip install -r requirements.txt
```

## 4. Running / Scripts
Chạy migration tạo bảng lần đầu (hoặc khi có migration mới) tại thư mục `backend/`:

```bash
alembic upgrade head
```

Để chạy server backend phục vụ dev (tự reload khi sửa code), chạy:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --workers 1
```
> [!WARNING]
> Bắt buộc phải để `--workers 1`. Hai worker không thể cùng lúc giành quyền điều khiển các cổng Serial vật lý trong `UartPool`.

## 5. Testing
Chạy tại thư mục `backend/` (đã kích hoạt môi trường ảo):

```bash
python -m pytest -q
```
Test dùng SQLite in-memory và không cần PostgreSQL hay phần cứng.

## 6. Configuration
Các biến môi trường cần thiết (có thể tạo file `.env` theo `cp .env.example .env`):
```bash
# Bắt buộc: Connection string để kết nối tới Database
DATABASE_URL="postgresql://postgres:postgres_password@localhost:5432/ecu_configurator"

# Tuỳ chọn: Mức độ log (DEBUG, INFO, WARNING, ERROR)
LOG_LEVEL="INFO"

# Tuỳ chọn: Danh sách origin FE được phép gọi API qua browser (JSON array).
# Mặc định chỉ cho phép http://localhost:5173. Thêm origin của máy khác trong LAN
# khi FE chạy ở host khác, nếu không browser sẽ chặn preflight. Non-browser client
# (curl, Postman, mobile) không bị CORS ảnh hưởng.
CORS_ORIGINS='["http://localhost:5173","http://192.168.1.10:5173"]'

# Tuỳ chọn: Cấu hình ghi log RX/TX xoay vòng phục vụ debug
TRAFFIC_LOG_ENABLED=true
TRAFFIC_LOG_PATH="logs/ecu_traffic.log"
TRAFFIC_LOG_MAX_BYTES=10485760
TRAFFIC_LOG_BACKUP_COUNT=19

# Tuỳ chọn: Cấu hình Multi-ECU session cookie & tự động nhả cổng
ECU_SESSION_COOKIE_NAME="ecu_session"
ECU_SESSION_IDLE_TTL_S=1800
ECU_WS_DISCONNECT_GRACE_S=60
```

---
**Ghi chú**: Các tài liệu thiết kế sâu hơn về kiến trúc, sequence diagram, API contract đã được dời sang thư mục `docs/`. Xem tại `docs/architecture/backend-architecture.md` và các API contract trong `docs/api/` (`tx-commands.md`, `rx-commands.md`, `ecu-lifecycle.md`, `sync-api.md`).
