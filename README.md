# ECU Configuration Platform over UART

Dự án cung cấp một nền tảng Web-based để cấu hình và theo dõi (telemetry) các bo mạch điều khiển ECU thông qua kết nối UART. Nền tảng cho phép người dùng định nghĩa các bản tin TxCommands và RxCommands một cách động (dynamic schemas) thay vì phải hardcode các mảng byte.

## 1. Điều kiện tiên quyết (Prerequisites)
Để chạy toàn bộ hệ thống (dành cho người dùng):
- **Docker** và **Docker Compose**.
Để phát triển (Development):
- Node.js 18+
- Python 3.11+
- PostgreSQL 15

## 2. Cấu trúc thư mục
```
ecu-config-platform/
├── backend/       # FastAPI, Pydantic, SQLModel, pyserial
├── frontend/      # React, Vite, TypeScript
├── docs/          # Tài liệu API, thiết kế kiến trúc, Changelog
├── scripts/       # Các script chạy tự động cho CI/CD và local dev
├── docker-compose.yml
└── README.md      # Tài liệu tổng quan (bạn đang đọc file này)
```

## 3. Setup & Installation
Nếu sử dụng **Docker Compose**:
```bash
cp .env.example .env
```
*(Nếu phát triển local không dùng docker, vui lòng xem README của từng module frontend/backend).*

## 4. Running / Scripts
Để khởi động toàn bộ dự án (Database + Backend + Frontend) bằng Docker Compose:

```bash
# Khởi động ở chế độ background (detached)
docker compose up -d --build

# Tắt các dịch vụ
docker compose down
```
Sau khi khởi động, bạn có thể truy cập:
- Frontend Dashboard: `http://localhost:5173`
- Backend API Docs: `http://localhost:8000/docs`

## 5. Configuration (Môi trường)
```bash
# Trong file .env
DATABASE_URL=postgresql://user:password@db:5432/ecu_db
```

## 6. Lưu ý về Hardware (COM Ports)
- **Linux**: Docker Compose mặc định mount toàn bộ `/dev:/dev` với quyền privileged, nên Backend container tự động nhận diện các cổng `/dev/ttyUSB0`.
- **Windows / Mac**: Rất khó để ánh xạ cổng COM vật lý vào Docker container. Với môi trường này, **khuyến nghị mạnh mẽ** chạy Backend thuần túy bằng Python trên máy Host, chỉ dùng Docker để chạy Database.
