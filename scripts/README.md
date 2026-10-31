# 🛠️ Hướng Dẫn Test Giao Tiếp UART Hai Chiều (TX & RX) Với ECU Ảo Trên WSL & Docker

Tài liệu này hướng dẫn cách kiểm thử toàn bộ luồng truyền nhận UART hai chiều giữa **Frontend (React/Vite)**, **Backend (FastAPI chạy trong Docker Container)** và **Mạch ECU Ảo (ECU Simulator)** trên môi trường **WSL2** mà không cần cắm phần cứng ECU thật:
- **Chiều TX (Frontend ➔ Backend ➔ ECU)**: Cấu hình và gửi lệnh từ Web xuống ECU.
- **Chiều RX (ECU ➔ Backend ➔ Frontend)**: ECU gửi dữ liệu (ACK phản hồi, telemetry cảm biến, lệnh tùy chỉnh) lên Backend và hiển thị thời gian thực (realtime) trên Console Log của Frontend.

---

## 📌 1. Kiến trúc Mô phỏng Hai Chiều

Hệ thống sử dụng công cụ `socat` trên Linux để tạo một cặp cổng Pseudo-Terminal (PTY) liên thông với nhau:
- **`/tmp/ttyV0`**: Dành cho Container Backend kết nối (`pyserial`).
- **`/tmp/ttyV1`**: Dành cho [`ecu_simulator.py`](ecu_simulator.py) lắng nghe (RX) và truyền dữ liệu (TX).

```mermaid
flowchart LR
    subgraph Browser [Trình duyệt Web]
        UI["🖥️ Frontend UI (React / Vite)<br/>- Trang Sending (Gửi TX)<br/>- Trang Dashboard (Console Log RX thời gian thực)"]
    end

    subgraph Host_WSL2 [Máy Host / WSL2]
        Sim[("🚗 scripts/ecu_simulator.py<br/>(Lắng nghe & Gửi qua /tmp/ttyV1)")]
        Socat[("🔗 socat PTY Pair<br/>/tmp/ttyV0 🔀 /tmp/ttyV1")]
        Sim <-->|pyserial| Socat
    end

    subgraph Docker_Container [Docker: ecu_configurator_backend]
        API["🌐 FastAPI API Layer<br/>:8000 & WebSocket /ws/logs"]
        UartClient["📡 UartClient (pyserial)<br/>- TX Writer<br/>- RX Reader + RxDispatcher"]
        API <--> UartClient
    end

    UI <==>|HTTP REST / WebSocket| API
    UartClient <==>|Volume Mount /tmp| Socat
```

---

## ⚙️ 2. Chuẩn Bị & Cấu Hình

### 2.1 Cài đặt `socat` và `pyserial` trên WSL
Mở terminal WSL (Ubuntu/Debian) và chạy lệnh:

```bash
sudo apt update && sudo apt install -y socat python3-serial
```

### 2.2 Đảm bảo `docker-compose.yml` có mount `/tmp`
Trong file [`docker-compose.yml`](../docker-compose.yml), service `backend` cần mount volume `/tmp:/tmp`, `/dev/pts:/dev/pts` và bật `privileged: true`:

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
Chạy script giả lập ECU hỗ trợ giao tiếp hai chiều:
```bash
cd /mnt/d/ecu-config-platform  # hoặc đường dẫn workspace của bạn
python3 scripts/ecu_simulator.py
```
Màn hình sẽ hiển thị:
```text
============================================================
🚗 ECU HARDWARE SIMULATOR (MÔ PHỎNG ECU QUA UART ẢO)
[-] Cổng kết nối : /tmp/ttyV1
[-] Baudrate     : 115200
[-] Auto-ACK     : TẮT
[-] Periodic TX  : TẮT
============================================================
[*] Đang kết nối tới cổng ảo...
[*] ECU Simulator sẵn sàng!
[*] Chế độ tương tác được kích hoạt. Gõ 'help' để xem danh sách lệnh.
ecu> 
```

💡 **Mẹo:** Bạn có thể bật sẵn chế độ tự động phản hồi ACK hoặc phát dữ liệu định kỳ ngay khi khởi động:
- Tự động gửi ACK khi nhận lệnh: `python3 scripts/ecu_simulator.py --auto-ack`
- Tự động phát telemetry mỗi 2 giây: `python3 scripts/ecu_simulator.py --periodic 2.0`
- Kết hợp cả hai: `python3 scripts/ecu_simulator.py --auto-ack --periodic 2.0`

---

### 🔹 Bước 3 (Terminal 3 - WSL/Host): Khởi động Docker Backend
Khởi động cơ sở dữ liệu PostgreSQL và Backend FastAPI:
```bash
docker compose up -d
```

Hoặc restart nếu backend container đã được khởi chạy từ trước:
```bash
docker restart ecu_configurator_backend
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

## 🖥️ 4. Kiểm Thử Chiều TX: Gửi Lệnh Từ Web Xuống ECU

### 1️⃣ Kết nối tới Cổng Ảo (Trang Parameters)
1. Trên thanh menu, chọn trang **Parameters**.
2. Tại khung **"Connect to a port manually"**:
   - **Ô nhập port**: Nhập chính xác `/tmp/ttyV0`
   - **Baudrate**: Chọn `115200 bps`
   - Bấm nút **Connect** (hoặc ấn `Enter`).
3. Toast thông báo màu xanh `Connected to /tmp/ttyV0 @ 115200 bps` sẽ xuất hiện.

---

### 2️⃣ Tạo Cấu Hình Lệnh TX (Trang TX Commands Configuration)
1. Vào trang **TX Commands Configuration**.
2. Bấm **Add Command**:
   - **Command Name**: `SET_ENGINE_SPEED`
   - **Opcode (Decimal, 0-255)**: `1` — ô này chỉ nhận số thập phân, gõ `0x01` sẽ bị lọc bỏ
   - **Description (Optional)**: `Configure engine parameters`
3. Thêm các trường dữ liệu (**Payload Fields**) bằng nút **Add Field**:
   - **Trường 1 (INPUT)**: Name: `target_speed`, Type: `INPUT`, Size: `2`, Default: `3500`
   - **Trường 2 (SELECT)**: Name: `mode`, Type: `SELECT`, Size: `1`, Options: `ECO (1)`, `SPORT (2)`
4. Bấm **Save Command**.

---

### 3️⃣ Gửi Lệnh Xuống ECU Ảo (Trang Sending)
1. Chuyển sang trang **Sending**.
2. Chọn lệnh: **`SET_ENGINE_SPEED`**.
3. Nhập thông số: `target_speed`: `3500`, `mode`: `ECO (1)`.
4. Bấm nút **Send to ECU** (nút bị khoá nếu chưa Connect ở bước 1).
5. Giao diện thông báo thành công và hiển thị chuỗi Frame Hex vừa gửi (ví dụ: `010300020DACC35F00`).

---

### 4️⃣ Quan sát Kết Quả Giải Mã Tại ECU Simulator
Tại **Terminal 2 (`ecu_simulator.py`)**, bạn sẽ thấy gói tin nhận từ Backend:
```text
==================== [ECU RX TỪ BACKEND #1 - 15:30:12] ====================
📥 Raw Frame (9 bytes): 010300020DACC35F00
🔓 COBS Decoded (8 bytes): 0100020DACC35F
  ├─ 🏷️  Command ID     : 1 (Hex: 0x01)
  ├─ 📏 Payload Length : 2 bytes
  ├─ 📦 Payload Raw    : 0DAC
  ├─ 🔢 Payload Int    : 3500
  └─ 🛡️  CRC16 Status   : ✅ HỢP LỆ (0xC35F)
```

---

## 📡 5. Kiểm Thử Chiều RX: Gửi Dữ Liệu Từ ECU Lên Backend

Bạn có 4 cách linh hoạt để gửi dữ liệu từ ECU lên Backend:

### 🌟 Cách 1: Gõ Lệnh Trực Tiếp Trong Terminal Simulator (REPL Interactive)
Tại prompt `ecu>` của **Terminal 2 (`ecu_simulator.py`)**, bạn có thể gõ các lệnh sau:

#### a) Gửi Frame tùy chỉnh (`send <cmd_id> [payload_hex]`):
```text
ecu> send 0x01 0DAC
```
Output tại Simulator:
```text
==================== [ECU TX LÊN BACKEND - 15:35:10 - MANUAL-SEND] ====================
📤 Raw Frame (9 bytes): 020106020DACD70700
  ├─ 🏷️  Command ID     : 1 (Hex: 0x01)
  ├─ 📏 Payload Length : 2 bytes
  ├─ 📦 Payload Raw    : 0DAC
  ├─ 🔢 Payload Int    : 3500
  └─ 🛡️  CRC16 CCITT    : 0xD707
[*] Đã truyền gói tin lên Backend thành công!
```

#### b) Gửi phản hồi ACK cho một lệnh (`ack <cmd_id> [status_hex]`):
```text
ecu> ack 0x01
```
*(Gửi phản hồi ACK cho Command `0x01` với mã trạng thái `0x00` - OK).*

#### c) Gửi gói tin đo lường mẫu (`telemetry`):
```text
ecu> telemetry
```
*(Gửi gói tin CMD `0xAA` chứa tốc độ vòng tua RPM và nhiệt độ).*

#### d) Bật/tắt phát định kỳ lúc đang chạy:
```text
ecu> periodic 2.0    # Bắt đầu phát mỗi 2 giây
ecu> periodic off    # Tắt phát định kỳ
```

#### e) Xem thông tin thống kê:
```text
ecu> status
```

---

### 🌟 Cách 2: Chế Độ Tự Động Phản Hồi (Auto-ACK Mode)
Khi bật chế độ này, mỗi khi bạn bấm **Send Command** trên Web Frontend, ECU sẽ tự động tạo và gửi ngay một gói tin phản hồi ACK lên Backend:

- **Bật ngay khi khởi động**:
  ```bash
  python3 scripts/ecu_simulator.py --auto-ack
  ```
- **Hoặc bật khi đang chạy trong console**:
  ```text
  ecu> auto-ack on
  ```

---

### 🌟 Cách 3: Chế Độ Phát Telemetry Định Kỳ (Periodic Telemetry)
Mô phỏng một ECU thực tế đang liên tục gửi thông số cảm biến (RPM, nhiệt độ, mã sequence) lên Backend:

```bash
python3 scripts/ecu_simulator.py --periodic 2.0
```
*(Mỗi 2 giây ECU sẽ tự đóng gói và gửi 1 frame CMD `0xAA` lên Backend).*

---

### 🌟 Cách 4: Dùng Tool Dòng Lệnh Độc Lập (`send_from_ecu.py`)
Nếu không muốn mở giao diện tương tác hoặc muốn dùng trong script tự động / CI:

```bash
# Gửi 1 gói tin CMD 0x01 kèm payload 0x0DAC
python3 scripts/send_from_ecu.py --cmd 0x01 --payload 0DAC

# Gửi lặp lại 5 lần, mỗi lần cách nhau 0.5 giây
python3 scripts/send_from_ecu.py --cmd 0x02 --payload "01 02 03" --repeat 5 --interval 0.5
```

---

## 👀 6. Quan Sát Kết Quả Gói Tin RX Trên Web Frontend & Backend

Ngay khi ECU gửi gói tin lên Backend:

1. **Trên Trình Duyệt Web (Frontend)**:
  - Chuyển sang trang **Dashboard** (`http://localhost:5173/`).
  - Nhìn vào ô **Console log**: Bạn sẽ thấy log chiều **`RX`** xuất hiện theo thời gian thực qua WebSocket.

2. **Qua REST API / Swagger UI**:
   - Truy cập: `http://localhost:8000/docs` ➔ `GET /api/v1/ecu/logs`
   - Hoặc curl:
     ```bash
     curl http://localhost:8000/api/v1/ecu/logs
     ```
   - Trả về **mảng** log đầy đủ gồm cả TX và RX (cũ nhất trước, tối đa 200 entry trong ring buffer):
     ```json
     [
       {
         "id": 2,
         "direction": "RX",
         "raw_frame_hex": "020106020DACD70700",
         "parsed_data": {
           "success": true,
           "command": "RX_ENGINE_STATE (0xA1)",
           "data": {
             "rpm": 3200,
             "coolant_temp_c": 86,
             "engine_flags": { "FLAGS": { "RUNNING": 1, "WARMED_UP": 1 } }
           },
           "message": null,
           "raw_cmd_hex": "A10C805603"
         },
         "timestamp": "2026-09-16T15:35:10.123456+00:00"
       }
     ]
     ```
   - Trong `data`, payload `INPUT` cho ra một số; payload `SELECT` cho ra một object lồng thêm một tầng cho mỗi option, và nếu option có khai báo bit thì tầng trong cùng là từng bit với giá trị `0`/`1`.

3. **Qua WebSocket trên Postman (Realtime Stream & 0 Byte Disk)**:
   Postman hỗ trợ kiểm thử WebSocket trực tiếp, giúp bạn theo dõi dữ liệu stream từ Backend trong RAM theo thời gian thực mà không làm phình dung lượng log trên ổ cứng:

   - **Bước 1**: Mở Postman, bấm vào nút **New** (ở góc trên bên trái) ➔ Chọn **WebSocket Request** (hoặc tab **WebSocket**).
   - **Bước 2**: Nhập URL kết nối WebSocket:
     ```text
     ws://localhost:8000/api/v1/ecu/ws/logs
     ```
   - **Bước 3**: Bấm nút **Connect**.
     - Khi kết nối thành công, Postman sẽ hiển thị chấm xanh **`Connected`** và nhận ngay gói tin snapshot lịch sử ban đầu:
       ```json
       {"type": "snapshot", "entries": [...]}
       ```
   - **Bước 4**: Tại terminal chạy `ecu_simulator.py`, gõ lệnh gửi gói tin bất kỳ:
     ```text
     ecu> ack 0x01
     # hoặc
     ecu> send 0x01 0DAC
     ```
   - **Bước 5**: Quay lại Postman, quan sát khung **Messages**: Gói tin RX mới sẽ xuất hiện ngay lập tức:
     ```json
     {
       "type": "entry",
       "entry": {
         "id": 1,
         "direction": "RX",
         "raw_frame_hex": "0201020103C14500",
         "parsed_data": {
           "success": false,
           "command": "Unknown (0x01)",
           "data": null,
           "message": "Command opcode 0x01 (1) is not defined.",
           "raw_cmd_hex": "0100"
         },
         "timestamp": "2026-09-16T14:00:12.120611+00:00"
       }
     }
     ```

  💡 **Lưu ý quan trọng nếu không thấy tin nhắn nhảy trên Postman:** Mỗi khi khởi động lại Backend container, Backend sẽ ở trạng thái ngắt kết nối (`disconnected`). Bạn cần kích hoạt Backend kết nối vào cổng UART ảo `/tmp/ttyV0` thì tiến trình đọc `UartReceiver` mới bắt đầu chạy:
  - **Cách 1 (Web UI)**: Vào trang **Parameters** ➔ Nhập `/tmp/ttyV0` @ `115200` ➔ Bấm **Connect**.
  - **Cách 2 (API/cURL)**:
  ```bash
  curl -X POST http://localhost:8000/api/v1/ecu/connect \
    -H "Content-Type: application/json" \
    -d '{"port": "/tmp/ttyV0", "baudrate": 115200}'
  ```

---

## 📦 6.1. Hợp đồng `parsed_data` và cách Console log đọc nó

Mọi entry log — cả TX lẫn RX, qua REST lẫn WebSocket — đều mang cùng một envelope do [`rx_dispatcher.py`](../backend/app/ecu_communication/dispatcher/rx_dispatcher.py) (chiều RX) và [`ecu_service.py`](../backend/app/services/ecu/ecu_service.py) (chiều TX) dựng ra:

| Trường | Ý nghĩa |
|---|---|
| `success` | `true` khi frame giải mã được trọn vẹn; `false` khi hỏng COBS/header, sai CRC, opcode chưa cấu hình, hoặc độ dài payload không khớp schema RX |
| `command` | Tên lệnh kèm opcode, ví dụ `RX_ENGINE_STATE (0xA1)`. Khi opcode chưa cấu hình sẽ là `Unknown (0xA1)` |
| `data` | Giá trị đã decode theo schema RX (chiều TX là payload vừa gửi). **Luôn `null` khi `success = false`** |
| `message` | Lý do thất bại. `null` với frame RX decode thành công; riêng entry TX thành công mang chuỗi `"Command sent successfully"` |
| `raw_cmd_hex` | Opcode + payload, trước khi mã hoá COBS |

**Quy tắc hiển thị của Console log** ([`LogTerminal.tsx`](../frontend/src/components/common/LogTerminal.tsx)): `success = true` thì hiện `command`, `success = false` thì hiện `message` ở đúng vị trí đó và tô màu lỗi. Hai trường này loại trừ nhau nên không bao giờ có chuyện hiện cả hai. Dòng hex `raw_frame_hex` luôn hiện ở cả hai trường hợp; riêng các cặp `key=value` decode từ `data` chỉ xuất hiện khi thành công.

> [!IMPORTANT]
> Frame RX chỉ decode được khi **đã có RX Command cấu hình sẵn với đúng opcode và đúng tổng số byte payload**. Thiếu cấu hình sẽ ra `Command opcode 0x.. is not defined.`, còn đúng opcode nhưng sai số byte sẽ ra cảnh báo lệch độ dài — cả hai đều là `success = false`. Tạo cấu hình ở trang **RX Commands Configuration** (ô **Opcode** cũng nhập số thập phân như bên TX).

---

## 🧪 7. Chạy Unit Tests Cho Bộ Codec & Simulator

Để kiểm tra tính toàn vẹn của thuật toán mã hóa COBS, CRC16 và độ tương thích với Backend parser:

```bash
python3 scripts/test_simulator.py
```
Kết quả:
```text
.......
----------------------------------------------------------------------
Ran 7 tests in 0.006s

OK
```

---

## 🛑 8. Ngắt Kết Nối & Dọn Dẹp

1. Tại Terminal chạy `ecu_simulator.py`: gõ `exit` hoặc bấm `Ctrl+C`.
2. Trên Web UI: vào trang **Parameters** và bấm **Disconnect**.
3. Tại Terminal chạy `socat`: bấm `Ctrl+C` để giải phóng cổng PTY.
