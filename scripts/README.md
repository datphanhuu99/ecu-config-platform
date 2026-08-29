# 🛠️ Hướng Dẫn Test Giao Tiếp UART Với ECU Ảo Trên WSL & Docker

Tài liệu này hướng dẫn cách kiểm thử toàn bộ luồng truyền nhận UART giữa **Backend (chạy trong Docker Container)** và **Mạch ECU Ảo (ECU Simulator)** trên môi trường **WSL2** mà không cần cắm phần cứng ECU thật.

---

## 📌 1. Kiến trúc Mô phỏng

Hệ thống sử dụng công cụ `socat` trên Linux để tạo một cặp cổng Pseudo-Terminal (PTY) liên thông với nhau:
- **`/tmp/ttyV0`**: Dành cho Container Backend kết nối (`pyserial`).
- **`/tmp/ttyV1`**: Dành cho Script `ecu_simulator.py` lắng nghe và giải mã gói tin.

```mermaid
flowchart LR
    subgraph Host_WSL2 [Máy Host / WSL2]
        Sim[("🚗 scripts/ecu_simulator.py<br/>(Lắng nghe /tmp/ttyV1)")]
        Socat[("🔗 socat PTY Pair<br/>/tmp/ttyV0 🔀 /tmp/ttyV1")]
        Sim <-->|pyserial| Socat
    end

    subgraph Docker_Container [Docker: ecu_backend]
        API["🌐 FastAPI API Layer<br/>POST /api/v1/ecu/..."]
        UartClient["📡 UartClient (pyserial)<br/>Kết nối /tmp/ttyV0"]
        API --> UartClient
    end

    UartClient <==>|Volume Mount /tmp| Socat
```

---

## ⚙️ 2. Chuẩn Bị & Cấu Hình

### 2.1 Cài đặt `socat` trên WSL
Mở terminal WSL (Ubuntu/Debian) và chạy lệnh:
```bash
sudo apt update && sudo apt install -y socat python3-serial
```

### 2.2 Đảm bảo `docker-compose.yml` có mount `/tmp`
Trong file `docker-compose.yml`, service `backend` cần mount volume `/tmp:/tmp` và bật `privileged: true`:

```yaml
  backend:
    privileged: true
    volumes:
      - /dev:/dev
      - /dev/pts:/dev/pts
      - /tmp:/tmp   # <-- Bắt buộc để container thấy cổng ảo từ WSL
```

---

## 🚀 3. Các Bước Thực Hiện Test (3 Terminal)

Mở **3 cửa sổ Terminal WSL riêng biệt** và thực hiện theo thứ tự:

### 🔹 Bước 1 (Terminal 1): Tạo cặp cổng Serial ảo với `sudo socat`
Chạy lệnh sau với quyền **`sudo`** (để Docker container có quyền đọc/ghi vào thiết bị PTY gốc `/dev/pts/*`) và **giữ nguyên terminal này chạy ngầm**:
```bash
sudo socat -d -d pty,raw,echo=0,link=/tmp/ttyV0,perm=0666,mode=0777 pty,raw,echo=0,link=/tmp/ttyV1,perm=0666,mode=0777
```
*(Nếu thành công, bạn sẽ thấy `socat` thông báo liên kết 2 PTY, ví dụ: `/dev/pts/3` và `/dev/pts/4`).*

💡 **Lưu ý:** Nếu sau đó backend vẫn báo lỗi `Permission denied`, mở thêm một terminal và chạy lệnh cấp quyền nhanh:

```bash
sudo chmod 666 /tmp/ttyV* /dev/pts/*
```

---

### 🔹 Bước 2 (Terminal 2): Khởi chạy ECU Simulator
Chạy script giả lập ECU để bắt đầu lắng nghe tại `/tmp/ttyV1`:
```bash
cd /mnt/d/ecu-config-platfom  # hoặc đường dẫn workspace của bạn
python3 scripts/ecu_simulator.py
```
Màn hình sẽ hiển thị:
```text
============================================================
🚗 ECU HARDWARE SIMULATOR (MÔ PHỎNG ECU QUA UART ẢO)
📡 Cổng kết nối : /tmp/ttyV1
⚡ Baudrate     : 115200
============================================================
[*] Đang chờ kết nối từ Backend / Web Platform...
```

---

### 🔹 Bước 3 (Terminal 3): Khởi động Docker Backend
Khởi động hệ thống Docker:
```bash
docker compose up -d
```

---

## 🧪 4. Gọi API Kiểm Thử (Swagger / Postman / cURL)

Bạn có thể truy cập tài liệu tương tác Swagger UI tại: **`http://localhost:8000/docs`**

### 1️⃣ Kết nối UART xuống cổng ảo
- **Endpoint**: `POST /api/v1/ecu/connect`
- **Body**:
  ```json
  {
    "port": "/tmp/ttyV0",
    "baudrate": 115200
  }
  ```
- **Response mong đợi**:
  ```json
  {
    "success": true,
    "message": "Connected successfully"
  }
  ```

---

### 2️⃣ Kiểm tra trạng thái kết nối
- **Endpoint**: `GET /api/v1/ecu/status`
- **Response mong đợi**:
  ```json
  {
    "success": true,
    "status": {
      "connected": true,
      "port": "/tmp/ttyV0",
      "baudrate": 115200,
      "error_count": 0,
      "last_updated": "..."
    }
  }
  ```

---

### 3️⃣ Gửi một lệnh cấu hình (Send TX Command)
- **Endpoint**: `POST /api/v1/ecu/{command_id}/send` *(ví dụ `command_id = 1` đã có trong DB)*
- **Body**:
  ```json
  {
    "payload": {
      "target_speed": 3500,
      "mode": 1
    }
  }
  ```
- **Response mong đợi từ Backend**:
  ```json
  {
    "success": true,
    "message": "Command sent",
    "frame_hex": "010300020DACC35F00"
  }
  ```

---

### 4️⃣ Ngắt kết nối UART
- **Endpoint**: `POST /api/v1/ecu/disconnect`
- **Response mong đợi**:
  ```json
  {
    "success": true,
    "message": "Disconnected successfully"
  }
  ```

---

## 📊 5. Kết Quả Hiển Thị Trên Màn Hình ECU Simulator

Khi bạn bấm gửi lệnh từ Backend, tại **Terminal 2** (`ecu_simulator.py`) sẽ lập tức in ra phân tích chi tiết của Frame:

```text
==================== [GÓI TIN #1 - 15:30:12] ====================
📥 Raw Frame (9 bytes): 010300020DACC35F00
🔓 COBS Decoded (8 bytes): 0100020DACC35F
  ├─ 🏷️  Command ID     : 1 (Hex: 0x01)
  ├─ 📏 Payload Length : 2 bytes
  ├─ 📦 Payload Raw    : 0DAC
  ├─ 🔢 Payload Int    : 3500
  └─ 🛡️  CRC16 Status   : ✅ HỢP LỆ (0xC35F)
```

---

## ❓ 6. Các Vấn Đề Thường Gặp (Troubleshooting)

| Lỗi | Nguyên nhân | Cách khắc phục |
| :--- | :--- | :--- |
| `[Errno 2] No such file or directory: '/tmp/ttyV0'` | Chưa chạy lệnh `socat` hoặc chưa mount `/tmp` vào Docker. | 1. Đảm bảo Terminal 1 đang chạy `sudo socat`.<br/>2. Kiểm tra `docker-compose.yml` có dòng `- /tmp:/tmp`.<br/>3. Chạy `docker compose restart backend`. |
| `[Errno 13] Permission denied: '/tmp/ttyV0'` | Quyền truy cập vào thiết bị PTY `/dev/pts/*` bị hạn chế bởi Linux Kernel. | 1. Chạy `socat` bằng quyền **`sudo`**.<br/>2. Đảm bảo `docker-compose.yml` đã mount `- /dev/pts:/dev/pts`.<br/>3. Chạy lệnh: `sudo chmod 666 /tmp/ttyV* /dev/pts/*`. |
| `ModuleNotFoundError: No module named 'serial'` | Môi trường Python trên WSL chưa có thư viện `pyserial`. | Chạy: `sudo apt install python3-serial` hoặc `pip install pyserial`. |
| `Command not found` (404) khi gửi API `/send` | ID lệnh chưa tồn tại trong cơ sở dữ liệu. | Tạo trước một Command và các trường Payload tương ứng qua API `POST /api/v1/tx-commands/`. |
