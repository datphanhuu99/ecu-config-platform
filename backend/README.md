# ECU Config Platform - Backend

Dịch vụ Backend (FastAPI) cho nền tảng ECU Config Platform. Quản lý cấu hình giao tiếp, cung cấp REST API, thực hiện kết nối vật lý với các thiết bị qua cổng Serial/UART và đẩy luồng dữ liệu thời gian thực thông qua WebSocket.

## 1. Điều kiện tiên quyết (Prerequisites)
- Python 3.11 trở lên.
- PostgreSQL 15 (có thể chạy local hoặc qua Docker).
- (Tuỳ chọn) `socat` hoặc công cụ tạo cổng PTY ảo nếu đang phát triển không có board mạch thật.

## 2. Cấu trúc thư mục chính
```text
backend/
├── app/
│   ├── api/routes/    # Các định tuyến HTTP (REST & WebSocket)
│   ├── core/          # Cấu hình biến môi trường, vòng đời ứng dụng
│   ├── db/            # Khởi tạo PostgreSQL session và repository
│   ├── domain/        # Logic nghiệp vụ, định nghĩa schema (SQLModel)
│   └── hardware/      # Module giao tiếp UART, thư viện parse COBS/CRC16
├── tests/
│   ├── unit/          # Unit test không cần DB hay phần cứng
│   └── integration/   # Test tích hợp API và WebSocket
├── requirements.txt   # Các dependency
└── main.py            # Entry point của ứng dụng
```
*(Cấu trúc mang tính minh hoạ, phụ thuộc vào source code thực tế).*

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
Để chạy server backend phục vụ dev (tự reload khi sửa code), chạy:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --workers 1
```
> [!WARNING]
> Bắt buộc phải để `--workers 1`. Hai worker không thể cùng lúc giành quyền điều khiển một cổng Serial vật lý.

## 5. Configuration
Các biến môi trường cần thiết (có thể tạo file `.env` theo `cp .env.example .env`):
```bash
# Bắt buộc: Connection string để kết nối tới Database
DATABASE_URL="postgresql://postgres:postgres_password@localhost:5432/ecu_config"

# Tuỳ chọn: Mức độ log (DEBUG, INFO, WARNING, ERROR)
LOG_LEVEL="INFO"

# Tuỳ chọn: Danh sách origin FE được phép gọi API qua browser (JSON array).
# Mặc định chỉ cho phép http://localhost:5173. Thêm origin của máy khác trong LAN
# khi FE chạy ở host khác, nếu không browser sẽ chặn preflight. Non-browser client
# (curl, Postman, mobile) không bị CORS ảnh hưởng.
CORS_ORIGINS='["http://localhost:5173","http://192.168.1.10:5173"]'
```

---
**Ghi chú**: Các tài liệu thiết kế sâu hơn về kiến trúc, sequence diagram, API contract đã được dời sang thư mục `docs/`. Xem tại `docs/architecture/backend-architecture.md` và `docs/api/contract.md`.
