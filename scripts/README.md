# 🛠️ Hướng Dẫn Test Giao Tiếp UART Với ECU Ảo Trên WSL & Docker

Tài liệu này hướng dẫn cách kiểm thử toàn bộ luồng truyền nhận UART giữa **Frontend (React/Vite)**, **Backend (chạy trong Docker Container)** và **Mạch ECU Ảo (ECU Simulator)** trên môi trường **WSL2** mà không cần cắm phần cứng ECU thật.

---

## 📌 1. Kiến trúc Mô phỏng

Hệ thống sử dụng công cụ `socat` trên Linux để tạo một cặp cổng Pseudo-Terminal (PTY) liên thông với nhau:
- **`/tmp/ttyV0`**: Dành cho Container Backend kết nối (`pyserial`).
- **`/tmp/ttyV1`**: Dành cho Script [`ecu_simulator.py`](file:///D:/ecu-config-platfom/scripts/ecu_simulator.py) lắng nghe và giải mã gói tin.

```mermaid
flowchart LR
    subgraph Browser [Trình duyệt Web]
        UI["🖥️ Frontend UI (React / Vite)<br/>http://localhost:5173"]
    end

    subgraph Host_WSL2 [Máy Host / WSL2]
        Sim[("🚗 scripts/ecu_simulator.py<br/>(Lắng nghe /tmp/ttyV1)")]
        Socat[("🔗 socat PTY Pair<br/>/tmp/ttyV0 🔀 /tmp/ttyV1")]
        Sim <-->|pyserial| Socat
    end

    subgraph Docker_Container [Docker: ecu_backend]
        API["🌐 FastAPI API Layer<br/>:8000"]
        UartClient["📡 UartClient (pyserial)<br/>Kết nối /tmp/ttyV0"]
        API --> UartClient
    end

    UI <==>|HTTP REST API| API
    UartClient <==>|Volume Mount /tmp| Socat
```

---

## ⚙️ 2. Chuẩn Bị & Cấu Hình

### 2.1 Cài đặt `socat` và `pyserial` trên WSL
Mở terminal WSL (Ubuntu/Debian) và chạy lệnh:

```bash
sudo apt update && sudo apt install -y socat python3-serial
```

### 2.2 Đảm bảo [`docker-compose.yml`](ecu-config-platfom/docker-compose.yml) có mount `/tmp`
Trong file [`docker-compose.yml`](file:///D:/ecu-config-platfom/docker-compose.yml), service `backend` cần mount volume `/tmp:/tmp`, `/dev/pts:/dev/pts` và bật `privileged: true`:

```yaml
  backend:
    privileged: true
    volumes:
      - /dev:/dev
      - /dev/pts:/dev/pts
      - /tmp:/tmp   # <-- Bắt buộc để container thấy cổng ảo từ WSL
```

---

## 🚀 3. Khởi Chạy Môi Trường Test
Thực hiện khởi động môi trường test theo 4 bước tương ứng với 4 terminal:

### 🔹 Bước 1 (Terminal 1 - WSL): Tạo cặp cổng Serial ảo với `sudo socat`
Chạy lệnh sau với quyền **`sudo`** (để Docker container có quyền đọc/ghi vào thiết bị PTY gốc `/dev/pts/*`) và **giữ nguyên terminal này chạy ngầm**:

```bash
sudo socat -d -d pty,raw,echo=0,link=/tmp/ttyV0,perm=0666,mode=0777 pty,raw,echo=0,link=/tmp/ttyV1,perm=0666,mode=0777
```
*(Nếu thành công, `socat` sẽ thông báo liên kết 2 PTY, ví dụ: `/dev/pts/3` và `/dev/pts/4`).*

💡 **Lưu ý cấp quyền:** Nếu sau đó backend báo lỗi `Permission denied`, mở thêm một cửa sổ terminal và chạy lệnh:
```bash
sudo chmod 666 /tmp/ttyV* /dev/pts/*
```

---

### 🔹 Bước 2 (Terminal 2 - WSL): Khởi chạy ECU Simulator
Chạy script giả lập ECU để bắt đầu lắng nghe tại `/tmp/ttyV1`:
```bash
cd /mnt/d/ecu-config-platfom  # hoặc đường dẫn workspace của bạn
python3 scripts/ecu_simulator.py
```
Màn hình sẽ hiển thị:
```text
============================================================
ECU HARDWARE SIMULATOR (MÔ PHỎNG ECU QUA UART ẢO)
[-] Cổng kết nối : /tmp/ttyV1
[-] Baudrate     : 115200
============================================================
[*] Đang chờ kết nối từ Backend / Web Platform...
```

---

### 🔹 Bước 3 (Terminal 3 - WSL/Host): Khởi động Docker Backend
Khởi động cơ sở dữ liệu PostgreSQL và Backend FastAPI:
```bash
docker compose up -d
```

Hoặc restart nếu backend container đã được khởi chạy:
```bash
docker restart <backend-container-id>
```

---

### 🔹 Bước 4 (Terminal 4 - Host/WSL): Khởi động Frontend
Khởi động giao diện React/Vite:
```bash
cd frontend
npm run dev
```
Mở trình duyệt truy cập: **`http://localhost:5173`**

---

## 🖥️ 4. Kiểm Thử Toàn Diện Trên Giao Diện Frontend (Web UI)

Sau khi giao diện Web đã mở tại `http://localhost:5173`, bạn thực hiện theo các bước sau:

### 1️⃣ Kết nối tới Cổng Ảo (Trang Parameters)
1. Trên thanh menu, chọn trang **Parameters**.
2. **Lưu ý quan trọng về quét cổng:** Khi bạn bấm nút **Refresh**, danh sách cổng tự động sẽ **không** thấy `/tmp/ttyV0` vì `/tmp/ttyV0` là liên kết PTY ảo, không phải thiết bị USB vật lý trong kernel.
3. Tại khung **"Connect to a port manually"**:
   - **Ô nhập port**: Nhập chính xác `/tmp/ttyV0`
   - **Baudrate**: Chọn `115200 bps`
   - Bấm nút **Connect** (hoặc ấn `Enter`).
4. Toast thông báo màu xanh `Connected to /tmp/ttyV0 @ 115200 bps` sẽ xuất hiện.
5. Cổng `/tmp/ttyV0` sẽ được lưu tự động và hiển thị trong danh sách với trạng thái **`Connected @ 115200 bps`** kèm nút **Disconnect**.

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ Connect to a port manually   [ /tmp/ttyV0    ]  [ 115200 bps ▾ ]  [Connect]│
└────────────────────────────────────────────────────────────────────────────┘
```

---

### 2️⃣ Tạo Cấu Hình Lệnh TX (Trang TX Commands Configuration)
*(Nếu Database của bạn chưa có lệnh nào, hãy tạo một lệnh mẫu)*:
1. Vào trang **TX Commands Configuration**.
2. Bấm **New Command**:
   - **Command ID**: `1` (hoặc Hex: `0x01`)
   - **Name**: `SET_ENGINE_SPEED`
   - **Description**: `Configure engine parameters`
3. Thêm các trường dữ liệu (**Fields / Payloads**):
   - **Trường 1 (INPUT)**:
     - Name: `target_speed`
     - Type: `INPUT`
     - Size: `2` (bytes)
     - Default Value: `3500`
   - **Trường 2 (SELECT)**:
     - Name: `mode`
     - Type: `SELECT`
     - Size: `1` (byte)
     - Thêm Options:
       - Option 1: Name `ECO`, Value `1`
       - Option 2: Name `SPORT`, Value `2`
4. Bấm **Save Command**.

---

### 3️⃣ Gửi Lệnh Xuống ECU Ảo (Trang Sending)
1. Chuyển sang trang **Sending**.
2. Góc trên bên phải hiển thị chấm xanh: **`Connected: /tmp/ttyV0 @ 115200 bps`**.
3. Chọn lệnh vừa tạo: **`SET_ENGINE_SPEED`**.
4. Nhập thông số cần gửi:
   - `target_speed`: `3500`
   - `mode`: Chọn `ECO` (`1`)
5. Bấm nút **Send Command**.
6. Giao diện thông báo thành công và hiển thị chuỗi Frame Hex vừa gửi (ví dụ: `010300020DACC35F00`).

---

### 4️⃣ Quan sát Kết Quả Giải Mã Tại ECU Simulator
Ngay khi bạn bấm **Send Command** trên Web, quay lại **Terminal 2 (`ecu_simulator.py`)**, bạn sẽ thấy màn hình console hiển thị gói tin được nhận, giải mã COBS và kiểm tra tính hợp lệ của CRC16:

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

### 6️⃣ Ngắt Kết Nối
Khi hoàn thành kiểm thử, quay lại trang **Parameters** và bấm nút **Disconnect** bên cạnh cổng `/tmp/ttyV0`.

---

## 🧪 5. Phương Án Dự Phòng: Gọi API Kiểm Thử (Swagger / cURL)

Nếu muốn test nhanh trực tiếp qua API không cần mở giao diện Web, bạn có thể truy cập Swagger UI tại: **`http://localhost:8000/docs`** hoặc dùng lệnh `curl`:

### 1️⃣ Kết nối UART xuống cổng ảo
- **Endpoint**: `POST /api/v1/ecu/connect`
```bash
curl -X POST http://localhost:8000/api/v1/ecu/connect \
  -H "Content-Type: application/json" \
  -d '{"port": "/tmp/ttyV0", "baudrate": 115200}'
```

### 2️⃣ Kiểm tra trạng thái kết nối
- **Endpoint**: `GET /api/v1/ecu/status`
```bash
curl http://localhost:8000/api/v1/ecu/status
```

### 3️⃣ Gửi lệnh cấu hình (Send TX Command)
- **Endpoint**: `POST /api/v1/ecu/1/send`
```bash
curl -X POST http://localhost:8000/api/v1/ecu/1/send \
  -H "Content-Type: application/json" \
  -d '{"payload": {"target_speed": 3500, "mode": 1}}'
```

### 4️⃣ Ngắt kết nối UART
- **Endpoint**: `POST /api/v1/ecu/disconnect`
```bash
curl -X POST http://localhost:8000/api/v1/ecu/disconnect
```
