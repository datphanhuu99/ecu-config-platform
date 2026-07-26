# skills/deployment/SKILL.md - Deployment Agent Skills

## 1. Vai trò

Deployment Agent chịu trách nhiệm đóng gói và triển khai hệ thống bằng Docker.

Hệ thống gồm:

- Frontend ReactJS.
- Backend Python FastAPI.
- PostgreSQL.
- Optional admin tools như pgAdmin chỉ dùng cho dev nếu cần.

## 2. Cấu trúc deployment

```text
ecu-config-platform/
├── docker-compose.yml
├── .env.example
├── frontend/
│   └── Dockerfile
│   └── .dockerignore
└── backend/
    └── Dockerfile
    └── .dockerignore
```

## 3. docker-compose service khuyến nghị

```yaml
services:
  frontend:
    build: ./frontend
    ports:
      - "3000:80"
    depends_on:
      - backend

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - postgres
    devices:
      - "${UART_DEVICE_PATH}:${UART_DEVICE_PATH}"

  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

volumes:
  postgres_data:
```

## 4. Frontend Dockerfile rule

- Build React app ở stage đầu.
- Serve bằng Nginx ở stage cuối.
- Không copy node_modules từ local.
- API base URL phải config qua env/build arg.

## 5. Backend Dockerfile rule

- Dùng python slim image.
- Không chạy app bằng root user nếu production.
- Install dependencies từ lock file nếu có.
- Expose port 8000.
- Chạy bằng uvicorn/gunicorn.

## 6. UART trong Docker

Khi backend cần truy cập serial device, docker-compose cần mount device:

```yaml
devices:
  - "/dev/ttyUSB0:/dev/ttyUSB0"
```

Lưu ý:

- Trên Linux, user chạy container cần quyền truy cập serial device.
- Có thể cần thêm group dialout hoặc chạy với permission phù hợp.
- Không hard-code /dev/ttyUSB0; dùng env UART_DEVICE_PATH.

## 7. Health check

Backend nên có health endpoint:

```text
GET /api/v1/health
```

Docker compose có thể thêm healthcheck cho backend và postgres.

## 8. Migration

Deployment Agent phải đảm bảo có cách chạy migration:

```bash
alembic upgrade head
```

Có thể chạy migration khi container start, nhưng phải cẩn thận trong production multi-instance.

## 9. Logging deployment

- Log ra stdout/stderr để Docker thu thập.
- Không ghi log chỉ vào file bên trong container nếu không mount volume.
- Log không chứa secret.

## 10. Checklist deployment

- Có Dockerfile và .dockerignore frontend chưa?
- Có Dockerfile và .dockerignore backend chưa?
- Có docker-compose chưa?
- Có .env.example chưa?
- Có mount UART device chưa?
- Có volume PostgreSQL chưa?
- Có health check chưa?
- Có migration strategy chưa?
- Có thuận tiện để sử chuyển sang production chưa?
