# ECU Config Platform - Backend

Backend service for the **ECU Config Platform**. Provides REST APIs to manage TX command configurations, a WebSocket stream for realtime communication log, and a background pipeline that reads/writes UART frames to the ECU.

## 🚀 Tech Stack
- **Framework:** [FastAPI](https://fastapi.tiangolo.com/)
- **Database ORM:** [SQLModel](https://sqlmodel.tiangolo.com/) (SQLAlchemy + Pydantic)
- **Database Engine:** PostgreSQL
- **Data Validation:** Pydantic V2
- **Hardware Communication:** pyserial (UART) + custom COBS/CRC16 frame codec
- **Realtime Push:** WebSocket (Starlette, native to FastAPI)
- **Server:** Uvicorn — must run with `--workers 1` (one UART port per process)

## 🗺 System Overview

### High-level architecture

```mermaid
flowchart TD
    UI["Frontend (React / browser)"]
    UI -- "HTTP REST" --> API
    UI -- "WebSocket" --> API

    subgraph BE["Backend process (Uvicorn workers=1)"]
        API["API layer<br/>REST: /tx-commands, /ecu/*<br/>WS: /ecu/ws/logs"]
        SVC["Service layer<br/>TxCommandService, EcuService"]
        REPO["Repository layer<br/>tx_command_repo"]
        subgraph ECU_DOM["ECU domain (infra)"]
            TR["transport/<br/>UartClient + RxReader + RxDispatcher"]
            ST["streaming/<br/>log_buffer (ring 200) + ws_broadcaster"]
            PR["protocol/<br/>COBS + CRC16 + frame builder/parser"]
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
    end

    REPO --> DB[("PostgreSQL")]
    TR <-- "UART bytes" --> ECU["ECU device"]
```

All flows below run inside the same single Uvicorn worker. The `UartClient` (serial port owner) and the `log_buffer` (ring of last 200 entries) are process-wide singletons; every request and every background thread shares them.

---

### Flow 1 — Command config CRUD (REST, no hardware)

**Purpose:** manage the schema (opcode, payload fields, options) of TX commands. Pure database CRUD, does not touch the UART.

**Routes:** `GET|POST|PUT|DELETE /api/v1/tx-commands[/{id}]`

```mermaid
sequenceDiagram
    autonumber
    participant FE as Frontend
    participant R as routes/tx_commands
    participant S as TxCommandService
    participant V as TxCommandValidator
    participant Repo as tx_command_repo
    participant DB as PostgreSQL

    FE->>R: POST /tx-commands { opcode, payloads[] }
    R->>S: create(payload)
    S->>V: validate_unique_payload_names + validate_payload_options
    V-->>S: OK
    S->>Repo: create_tx_command_full(command, payloads)
    Repo->>DB: INSERT tx_command + tx_payload + tx_payload_option
    DB-->>Repo: rows
    Repo-->>S: TxCommand (with nested rows)
    S-->>R: 201 Created
    R-->>FE: JSON
```

`GET` uses `selectinload` on the nested relationship so the response never triggers N+1 queries. `PUT` performs a **deep upsert** — existing children are updated in place, only rows missing from the request are deleted.

---

### Flow 2 — UART connection lifecycle (REST)

**Purpose:** open or close the serial port and, as a side effect, start or stop the background RX threads that live alongside the port.

**Routes:** `POST /api/v1/ecu/connect`, `POST /api/v1/ecu/disconnect`, `GET /api/v1/ecu/{status,ports}`

```mermaid
sequenceDiagram
    autonumber
    participant FE as Frontend
    participant R as routes/ecu_control
    participant S as EcuService
    participant UC as UartClient
    participant SR as serial.Serial
    participant RXR as RxReader (thread)
    participant RXD as RxDispatcher (thread)

    FE->>R: POST /ecu/connect { port, baudrate }
    R->>S: connect(port, baudrate)
    S->>UC: connect(...)
    UC->>UC: acquire _writer_lock
    UC->>SR: open port + reset_input_buffer()
    UC->>RXD: start()  (thread begins consuming _rx_queue)
    UC->>RXR: start(serial_conn)  (thread begins reading bytes)
    UC-->>S: OK
    S-->>R: {"success": true}
    R-->>FE: 200
    Note over RXR,RXD: Both threads now run until disconnect

    FE->>R: POST /ecu/disconnect
    R->>S: disconnect()
    S->>UC: disconnect()
    UC->>RXR: stop()  (join)
    UC->>RXD: stop()  (join)
    UC->>UC: drain leftover frames from _rx_queue
    UC->>SR: close port
    UC-->>S: OK
```

The pipeline is torn down in a specific order (reader → dispatcher → drain queue → close port) so a reconnect always starts on a clean queue.

---

### Flow 3 — Send command to ECU (TX)

**Purpose:** assemble a frame from a stored command definition and a user-supplied payload, then write it to the serial port.

**Route:** `POST /api/v1/ecu/{id}/send`

```mermaid
sequenceDiagram
    autonumber
    participant FE as Frontend
    participant R as routes/ecu_control
    participant ES as EcuService
    participant TS as TxCommandService
    participant V as TxCommandValidator
    participant FB as frame_builder
    participant UC as UartClient
    participant SR as serial port
    participant LB as log_buffer
    participant WB as ws_broadcaster

    FE->>R: POST /ecu/{id}/send { payload }
    R->>ES: send_command_to_ecu(id, payload)
    ES->>TS: get_by_id(id)  (with selectinload)
    TS-->>ES: TxCommand + payloads
    loop for each payload field
        ES->>V: validate_send_payload(meta, value)
        V-->>ES: int
    end
    ES->>FB: build_frame(opcode, data)
    FB-->>ES: bytes (CMD+Len+Data+CRC16 → COBS)
    ES->>UC: send_frame(bytes)
    UC->>SR: write + flush (holds _writer_lock)
    UC-->>ES: OK
    ES->>LB: append(direction=TX, opcode, raw_bytes, parsed)
    LB->>WB: notify(entry)  (observer)
    WB-->>FE: WS message {"type":"entry", ...}
    ES-->>R: {"success": true, "frame_hex": ...}
    R-->>FE: 200
```

The write path holds only `_writer_lock`; the RX thread reads through a different code path with no lock, so **TX never blocks RX and RX never blocks TX**.

---

### Flow 4 — Receive from ECU (RX, background)

**Purpose:** continuously drain bytes coming from the ECU, split them into frames, decode them, and hand each frame to the log buffer. This flow is **not triggered by any HTTP request** — it runs from the moment `connect` succeeds until `disconnect` is called.

```mermaid
sequenceDiagram
    autonumber
    participant ECU as ECU device
    participant SR as serial port
    participant RXR as RxReader (thread)
    participant Q as _rx_queue
    participant RXD as RxDispatcher (thread)
    participant FP as frame_parser
    participant LB as log_buffer
    participant WB as ws_broadcaster

    ECU->>SR: bytes... 0x00
    loop reader loop (timeout 100 ms)
        RXR->>SR: read(1)
        alt got byte
            RXR->>RXR: append to buffer
            alt byte == 0x00 (frame delimiter)
                RXR->>Q: put_nowait(frame)
            end
        else timeout
            RXR->>RXR: check _stop_event
        end
    end

    loop dispatcher loop
        RXD->>Q: get(timeout=100 ms)
        Q-->>RXD: frame
        RXD->>FP: parse_frame(frame)
        FP-->>RXD: ParsedFrame (cmd, data, crc_ok) or None
        RXD->>LB: append(direction=RX, opcode, hex, parsed)
        LB->>WB: notify(entry)
    end
```

Backpressure: the queue is bounded (`maxsize=1000`). If the ECU floods faster than the dispatcher can drain, `put_nowait` fails and `RxReader` counts a drop rather than blocking — the port keeps being read at full speed.

---

### Flow 5 — Realtime log stream (WebSocket)

**Purpose:** push every TX and RX entry to all connected UI clients within a few milliseconds. This is the primary channel; REST `GET /ecu/logs` is a fallback.

**Route:** `WS /api/v1/ecu/ws/logs`

```mermaid
sequenceDiagram
    autonumber
    participant FE as Frontend
    participant R as routes/log_stream
    participant WB as ws_broadcaster
    participant LB as log_buffer
    participant TH as any source thread<br/>(RxDispatcher, EcuService)

    FE->>R: WebSocket handshake /ecu/ws/logs
    R->>WB: subscribe(ws)
    R->>LB: list_entries()
    LB-->>R: last 200 entries
    R->>FE: send_text {"type":"snapshot","entries":[...]}
    Note over R,FE: Client dedupes by entry.id on top of the snapshot

    par background traffic
        TH->>LB: append(entry)
        LB->>WB: notify(entry)  (observer)
        WB->>WB: schedule send on the main event loop<br/>(run_coroutine_threadsafe)
        WB->>FE: send_text {"type":"entry","entry":{...}}
    end

    FE-xR: WebSocket close
    R->>WB: unsubscribe(ws)
    Note right of WB: logs "sent=X, dropped=Y"
```

A slow client that cannot receive within 1 second is dropped silently (`asyncio.wait_for` timeout), so the dispatcher and every other client are never blocked by a hung TCP connection.

---

### Flow 6 — Log snapshot pull (REST fallback)

**Purpose:** one-shot pull of the last 200 entries. Idempotent, safe to call from curl or any monitoring tool.

**Route:** `GET /api/v1/ecu/logs`

```mermaid
sequenceDiagram
    autonumber
    participant Client as curl / monitoring / FE fallback
    participant R as routes/ecu_control
    participant S as EcuService
    participant LB as log_buffer

    Client->>R: GET /ecu/logs
    R->>S: get_logs()
    S->>LB: list_entries()
    LB-->>S: last 200 entries
    S-->>R: EcuLogEntry[]
    R-->>Client: 200 [ entries ]
```

Reads only — no side effect on the ring buffer, no interaction with the UART.

## ⚙️ Prerequisites
- Python 3.11+
- PostgreSQL 15 (locally or via `docker-compose`)

## 🛠️ Local Setup & Execution

1. **Install dependencies:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Configure Environment Variables:**
   ```bash
   export DATABASE_URL="postgresql://postgres:postgres_password@localhost:5432/ecu_config"
   export LOG_LEVEL="INFO"        # optional; defaults to INFO
   ```
   When running through `docker-compose`, use `db` instead of `localhost`.

3. **Run the Development Server:**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --workers 1
   ```
   `--workers 1` is mandatory: multiple processes cannot open the same UART port.

4. **Database Initialization:**
   On startup the `lifespan` handler runs `init_db()`, which calls `SQLModel.metadata.create_all()` to create any missing tables. Alembic migrations are not yet wired in — schema evolution should be planned before production.

## 🧪 Testing

```
backend/tests/
├── unit/          # pure-function tests (frame codec, validators, RX threads, WS broadcaster)
└── integration/   # TestClient with real WebSocket handshake
```

Run everything:
```bash
pytest tests -q
```

Run only unit or only integration:
```bash
pytest tests/unit -q
pytest tests/integration -q
```

## 🐳 Running with Docker

```bash
# Build the image
docker build -t ecu-backend .

# Run the container (Linux host with a USB serial adapter)
docker run -p 8000:8000 \
  -e DATABASE_URL="postgresql://user:pass@host:5432/db" \
  --device=/dev/ttyUSB0 \
  ecu-backend
```

For the full stack (frontend + backend + PostgreSQL), use the root-level `docker-compose.yml`.

## 📖 API Documentation

Once the server is running:

- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **WebSocket:** `ws://localhost:8000/api/v1/ecu/ws/logs`
  - First message on connect: `{ "type": "snapshot", "entries": [...] }`
  - Then per frame: `{ "type": "entry", "entry": { ... } }`

Quick manual check without a browser:
```bash
websocat ws://localhost:8000/api/v1/ecu/ws/logs
# or
wscat -c ws://localhost:8000/api/v1/ecu/ws/logs
```

## 🔧 Key Features
- **Background RX pipeline** — a dedicated reader thread drains the serial port continuously, so no frame is lost while the frontend is idle.
- **Realtime WebSocket push** — every TX and RX frame is fanned out to all connected clients within a few milliseconds of `log_buffer.append`.
- **Idempotent REST log endpoint** — `GET /ecu/logs` is safe to poll from any tool (curl, monitoring) without side effects; kept as a fallback if WebSocket is blocked.
- **Nested data syncing** — deep upsert for `Command → Payloads → Options` preserves IDs and avoids destructive delete-then-recreate.
- **N+1 prevention** — `selectinload` on nested reads through the repository layer.
- **Structured logging** — every module uses `getLogger(__name__)`, so log levels can be tuned per package via `LOG_LEVEL`.
- **CORS enabled** — ready to be consumed by any modern frontend.
