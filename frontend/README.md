# ECU Config Platform - Frontend

Giao diện người dùng (Dashboard) của dự án, cung cấp màn hình để định nghĩa các commands, quản lý ECU và hiển thị luồng dữ liệu (logs) theo thời gian thực (Real-time).

## 1. Điều kiện tiên quyết (Prerequisites)
- Node.js version 18 trở lên.
- Npm package manager.
- Backend server phải đang chạy để gọi API và kết nối WebSocket.

## 2. Cấu trúc thư mục (Tham khảo)
```
frontend/
├── src/
│   ├── components/  # Các component UI dùng chung
│   ├── pages/       # Các trang chính (Dashboard, Config)
│   ├── hooks/       # Custom React Hooks (vd: useWebSocket)
│   ├── api/         # Các module gọi HTTP tới Backend
│   └── App.tsx      # Entry component
├── package.json
└── vite.config.ts
```

## 3. Setup & Installation
Chạy lệnh sau tại thư mục `frontend/` để tải các thư viện:
```bash
npm install
```

## 4. Running / Scripts
Các lệnh phát triển chính:
```bash
# Bật dev server, hỗ trợ Hot-Module Replacement (HMR)
npm run dev

# Build ra file tĩnh chuẩn bị đưa lên Production
npm run build

# Chạy Linter kiểm tra code
npm run lint
```

## 5. Configuration
Ứng dụng frontend cần biết địa chỉ backend. Biến môi trường thường được config qua các file `.env` (ví dụ `.env.development`):
```bash
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_BASE_URL=ws://localhost:8000
```
