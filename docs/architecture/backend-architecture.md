# Backend Architecture & Data Flow

Tài liệu này mô tả kiến trúc kỹ thuật của Backend (FastAPI) trong nền tảng ECU Configurator, bao gồm ranh giới hệ thống, các luồng tương tác (Sequence Diagrams) và các luồng xử lý phần cứng.

## 1. System Boundaries (Ranh giới hệ thống)

Backend chịu trách nhiệm:
- Cung cấp REST APIs để quản lý cấu hình TX/RX Commands.
- Quản lý bộ đệm `rx_registry` trên RAM để decode dữ liệu telemetry tốc độ cao mà không làm nghẽn Database.
- Duy trì kết nối UART/PTY với ECU vật lý.
- Đẩy dữ liệu log realtime qua WebSocket cho các UI clients.
- Lưu trữ bền vững log các bản tin RX/TX ra file xoay vòng (`logs/ecu_traffic.log`, tối đa 10 MB/file, 20 files) phục vụ debug.

Backend KHÔNG chịu trách nhiệm:
- Render giao diện UI.
- Quản lý trạng thái kết nối người dùng (hiện tại không có Authentication).

## 2. High-level architecture

```mermaid
flowchart TD
    UI["Frontend (React / browser)"]
    UI -- "HTTP REST" --> API
    UI -- "WebSocket" --> API

    subgraph BE["Backend process (Uvicorn workers=1)"]
        API["API layer<br/>REST: /tx-commands, /rx-commands, /ecu/*, /sync/*<br/>WS: /ecu/ws/logs"]
        SVC["Service layer<br/>services/commands (Tx/Rx), services/ecu (EcuService), services/sync (SyncService)"]
        REPO["Repository layer<br/>TxCmdRepo, RxCmdRepo"]
        subgraph ECU_DOM["ecu_traffic (infra)"]
            TR["transport/<br/>UartClient + UartReceiver + RxDispatcher"]
            ST["streaming/<br/>log_buffer (ring 200) + ws_broadcaster"]
            PR["protocol/<br/>COBS + CRC16 + frame builder/parser<br/>+ rx_registry + rx_payload_parser"]
        end
        API --> SVC
        API -- "WS reads" --> ST
        SVC --> REPO
        SVC --> TR
        SVC --> ST
        SVC --> PR
        TR --> PR
        TR -- "append entry" --> ST
        ST -- "observer notify" --> API
        LG["loggers/<br/>TrafficFileLogger (QueueListener + RotatingFileHandler)"]
        ST -- "observer notify" --> LG
    end

    REPO --> DB[("PostgreSQL")]
    TR <-- "UART bytes" --> ECU["ECU device"]
```

Tất cả các luồng dưới đây chạy trong cùng 1 process Uvicorn worker (`--workers 1`). `uart_pool` quản lý nhiều `UartClient` + `LogBuffer` độc lập theo từng phiên operator (`ecu_session` cookie), đảm bảo khóa độc quyền từng cổng UART; `rx_registry` là cache singleton dùng chung. Schema DB được quản lý qua **Alembic** (`alembic/`).

---

## 3. Các luồng nghiệp vụ chính (Sequence Diagrams)

### Flow 1: Command config CRUD (REST, no hardware)
**Mục đích:** Quản lý schema (opcode, payload) của TX commands (lưu DB, không chạm UART).

```mermaid
sequenceDiagram
    autonumber
    participant FE as Frontend
    participant R as routes/tx_commands
    participant S as TxCommandService
    participant V as TxCmdValidator
    participant Repo as TxCmdRepo
    participant DB as PostgreSQL

    FE->>R: POST /tx-commands { opcode, payloads[] }
    R->>S: create(payload)
    S->>V: validate_command(payload)
    V-->>S: OK
    S->>Repo: save(build_tx_command(command, payloads))
    Repo->>DB: INSERT tx_command + tx_payload + tx_payload_option
    DB-->>Repo: rows
    Repo-->>S: get_command_by_id (nested rows eager-loaded)
    S-->>R: 201 Created
    R-->>FE: JSON
```

### Flow 1b: RX Command config CRUD & In-Memory Registry
**Mục đích:** Quản lý cấu trúc RX command 4 cấp và tự động đồng bộ in-memory cache `RxRegistry`.

```mermaid
sequenceDiagram
    autonumber
    participant FE as Frontend
    participant R as routes/rx_commands
    participant S as RxCommandService
    participant V as RxCmdValidator
    participant Repo as RxCmdRepo
    participant Reg as rx_registry (RAM)
    participant DB as PostgreSQL

    FE->>R: POST /rx-commands { opcode, payloads[] }
    R->>S: create(payload)
    S->>V: validate_command(payload)
    V-->>S: OK
    S->>Repo: save(build_rx_command(command, payloads))
    Repo->>DB: INSERT rx_command + payloads + options + bits
    DB-->>Repo: rows
    Repo-->>S: get_command_by_id (4 levels loaded)
    S->>Reg: sync_command(RxCommand)  (updates RAM map)
    S-->>R: 201 Created
    R-->>FE: JSON
```

### Flow 2: UART connection lifecycle
**Mục đích:** Mở/đóng kết nối COM port, điều khiển background threads (RX).

```mermaid
sequenceDiagram
    autonumber
    participant FE as Frontend
    participant R as routes/ecu_control
    participant S as EcuService
    participant UC as UartClient
    participant SR as serial.Serial
    participant RXR as UartReceiver (thread)
    participant RXD as RxDispatcher (thread)

    FE->>R: POST /ecu/connect { port, baudrate }
    R->>S: connect(port, baudrate)
    S->>UC: connect(...)
    UC->>UC: acquire _writer_lock
    UC->>SR: open port + reset_input_buffer()
    UC->>RXD: start()
    UC->>RXR: start(serial_conn)
    UC-->>S: OK
    S-->>R: {"success": true}
    R-->>FE: 200
```

### Flow 3: Send command to ECU (TX)
**Mục đích:** Đóng gói frame từ config lưu sẵn và payload động, gửi xuống port.

```mermaid
sequenceDiagram
    autonumber
    participant FE as Frontend
    participant R as routes/ecu_control
    participant ES as EcuService
    participant TS as TxCommandService
    participant FB as frame_builder
    participant UC as UartClient
    participant SR as serial port
    participant LB as log_buffer
    participant WB as ws_broadcaster

    FE->>R: POST /ecu/{id}/send { payload }
    R->>ES: send_command_to_ecu(id, payload)
    ES->>TS: get_by_id(id)
    TS-->>ES: TxCommand + payloads
    ES->>FB: build_frame(opcode, data)
    FB-->>ES: bytes (CMD+Data+CRC16 → COBS)
    ES->>UC: send_frame(bytes)
    UC->>SR: write + flush
    UC-->>ES: OK
    ES->>LB: append(direction=TX, raw_frame_hex, parsed_data)
    LB->>WB: notify(entry)
    WB-->>FE: WS message {"type":"entry", ...}
    ES-->>R: {"success": true, ...}
    R-->>FE: 200
```

### Flow 4: Receive from ECU (RX, background)
**Mục đích:** Thread ngầm đọc byte liên tục, tách frame COBS (`0x00`) hoặc dòng free-style text (`\r\n`), decode CRC16/telemetry nhờ RAM Registry hoặc log trực tiếp dạng `FREE TEXT`.

```mermaid
sequenceDiagram
    autonumber
    participant ECU as ECU device
    participant SR as serial port
    participant RXR as UartReceiver (thread)
    participant Q as _rx_queue
    participant RXD as RxDispatcher (thread)
    participant FP as frame_parser / free_text
    participant REG as rx_registry (RAM)
    participant PP as rx_payload_parser
    participant LB as log_buffer
    participant WB as ws_broadcaster

    ECU->>SR: bytes... 0x00 (COBS) or text\r\n
    loop reader loop (timeout 100 ms)
        RXR->>SR: read(n)
        RXR->>RXR: append to buffer
        alt byte == 0x00
            RXR->>Q: put_nowait(cobs_frame)
        else ends with \r\n (printable UTF-8)
            RXR->>Q: put_nowait(text_frame)
        end
    end

    loop dispatcher loop
        RXD->>Q: get(timeout=100 ms)
        alt decode_free_text(frame) != None
            RXD->>LB: append(direction=RX, command="FREE TEXT", ...)
        else COBS frame
            RXD->>FP: parse_frame(frame)
            FP-->>RXD: ParsedFrame (cmd, data, crc_ok)
            RXD->>REG: find_command(opcode, len)
            REG-->>RXD: schema, warning
            RXD->>PP: parse_rx_payload(data, schema)
            PP-->>RXD: decoded dict
            RXD->>LB: append(direction=RX, ...)
        end
        LB->>WB: notify(entry)
    end
```

### Flow 5: Realtime log stream (WebSocket)

```mermaid
sequenceDiagram
    autonumber
    participant FE as Frontend
    participant R as routes/log_stream
    participant WB as ws_broadcaster
    participant LB as log_buffer
    participant TH as any source thread

    FE->>R: WS handshake /ecu/ws/logs
    R->>WB: subscribe(ws)
    R->>LB: list_entries()
    LB-->>R: last 200 entries
    R->>FE: send_text {"type":"snapshot","entries":[...]}

    par background traffic
        TH->>LB: append(entry)
        LB->>WB: notify(entry)
        WB->>FE: send_text {"type":"entry","entry":{...}}
    end
```

## 4. Error Handling & Retry Rules
- **Lỗi nghiệp vụ tập trung:** validator và service raise exception trong `app/core/exceptions.py`, không import FastAPI. Handler duy nhất `domain_error_handler` trong `app/main.py` đổi sang HTTP với body `{"detail": ...}`:

  | Exception | HTTP |
  |---|---|
  | `NotFoundError` | 404 |
  | `ConflictError` (gồm `EcuNotConnectedError`) | 409 |
  | `DomainValidationError`, `EcuConnectionError` | 400 |
  | `InvalidConfigurationError`, `EcuCommunicationError` | 500 |

  Route vẫn có thể raise `HTTPException` cho lỗi thuần HTTP (định dạng/kích thước file upload). Input sai schema Pydantic trả `422` theo mặc định của FastAPI.
- **Lỗi UART:** `UartClient` raise `UartConnectError`, `UartNotConnectedError`, `UartWriteError` (cùng gốc `UartError`, định nghĩa trong `core/exceptions.py`, không kế thừa `DomainError`) kèm stack trace trong log. `EcuService` dịch sang lỗi nghiệp vụ; exception không lường trước không bị nuốt.
- **Queue Overflow:** Queue có `maxsize=1000`. Nếu ECU bắn dữ liệu quá nhanh, RXDispatcher xử lý không kịp, UartReceiver sẽ drop frame (lỗi không chặn thread đọc).
- **Client treo WebSocket:** Nếu UI ngắt kết nối không sạch, WebSocket broadcaster áp dụng timeout `asyncio.wait_for`. Nếu không gửi được trong vòng 1s, socket đó bị drop silently để không nghẽn các clients khác.
- **N+1 Prevention:** Các thao tác truy vấn CSDL 4 cấp độ đều dùng `selectinload` để xử lý eager load.
- **Multi-ECU Port Locking & Auto-Release:** `UartPool` khóa độc quyền từng cổng theo `ecu_session` cookie (`409 Conflict` nếu trùng cổng, hỗ trợ `force=True` takeover). Cổng tự động được giải phóng trong 3 trường hợp: (1) operator gọi `/ecu/disconnect`, (2) background reaper phát hiện idle quá `ECU_SESSION_IDLE_TTL_S` (30 phút) hoặc mất WebSocket quá `ECU_WS_DISCONNECT_GRACE_S` (60s), và (3) `UartReceiver` gặp `SerialException` (rút cáp USB đột ngột) — tự nhả khóa ngay lập tức và dọn dẹp trên thread riêng. Khi server shutdown, `lifespan` gọi `uart_pool.disconnect_all()`.
- **Non-blocking Traffic File Logging:** `TrafficFileLogger` đăng ký làm subscriber của từng `LogBuffer` (ghi kèm nhãn `port=...` vào chung 1 file xoay vòng `logs/ecu_traffic.log`), đẩy bản ghi vào `queue.Queue` trên RAM (`put_nowait`) và dùng `QueueListener` chạy ở background thread riêng để ghi xuống `RotatingFileHandler` (10 MB/file, 19 file backup). Nhờ vậy việc ghi đĩa hay đổi tên 19 file khi xoay vòng không bao giờ làm nghẽn luồng `RxDispatcher` hay HTTP TX.
