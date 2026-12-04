# ECU Configurator over UART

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
├── backend/                # FastAPI, Pydantic, SQLModel, Alembic, pyserial
├── frontend/               # React, Vite, TypeScript
├── nginx/                  # Reverse proxy config cho production
├── docs/                   # Tài liệu API, thiết kế kiến trúc, Changelog
├── scripts/                # Các script chạy tự động cho CI/CD và local dev
├── docker-compose.yml      # Dev (DB + migrate + Backend; Frontend chạy npm run dev)
├── docker-compose.prod.yml # Production (DB + migrate + Backend + Frontend + Nginx)
├── .env.example            # Mẫu biến môi trường
└── README.md               # Tài liệu tổng quan (bạn đang đọc file này)
```

## 3. Setup & Installation
Nếu sử dụng **Docker Compose**:
```bash
cp .env.example .env
```
*(Nếu phát triển local không dùng docker, vui lòng xem README của từng module frontend/backend).*

## 4. Running / Scripts

### Development (Windows/WSL + `npm run dev`)
```bash
# Chạy Database + Alembic migration + Backend
docker compose up -d --build

# Chạy Frontend ở thư mục frontend/
cd frontend && npm run dev
```
Truy cập:
- Frontend Dashboard: `http://localhost:5173`
- Backend API Docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### Production (Linux — Full stack qua Nginx)
```bash
cp .env.example .env
# Cập nhật POSTGRES_PASSWORD, CORS_ORIGINS trong .env

docker compose -f docker-compose.prod.yml up -d --build
```
Nginx là điểm vào duy nhất (`http://<host>:${NGINX_PORT:-80}`), phục vụ Frontend SPA và reverse-proxy `/api/` + WebSocket sang Backend nội bộ.

```bash
# Tắt các dịch vụ
docker compose down
# hoặc production:
docker compose -f docker-compose.prod.yml down
```

## 5. Configuration (Môi trường)
```bash
# Trong file .env
DATABASE_URL=postgresql://user:password@db:5432/ecu_configurator
```

## 6. Lưu ý về Hardware (COM Ports)
- **Linux**: Docker Compose mặc định mount toàn bộ `/dev:/dev` với quyền privileged, nên Backend container tự động nhận diện các cổng `/dev/ttyUSB0`.
- **Windows / Mac**: Rất khó để ánh xạ cổng COM vật lý vào Docker container. Với môi trường này, **khuyến nghị mạnh mẽ** chạy Backend thuần túy bằng Python trên máy Host, chỉ dùng Docker để chạy Database.
