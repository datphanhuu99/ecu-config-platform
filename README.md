# ECU Configuration Platform over UART

This project provides a complete web platform for configuring Electronic Control Units (ECUs) over a UART connection. The stack consists of a React (Vite + TypeScript) frontend, a Python (FastAPI) backend, and a PostgreSQL database, all containerized with Docker.

## Project Structure
```text
ecu-config-platform/
├── README.md
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── protocol.py      # UART Frame Builder & Parser
│   │   ├── serial_client.py # Mock/Physical Serial Communication
│   │   └── crud.py
│   ├── requirements.txt
│   └── Dockerfile
└── frontend/
    ├── src/
    ├── index.html
    ├── package.json
    ├── vite.config.ts
    └── Dockerfile
```

---

## UART Custom Protocol Specification

To communicate safely with the ECU, we define a standard binary packet format. This frame format ensures data integrity via start-of-frame identifiers, dynamic length, and checksum validation.

### 1. Frame Structure

| Byte Index | Field Name | Size (Bytes) | Description | Value / Example |
| :--- | :--- | :--- | :--- | :--- |
| 0 - 1 | **Header** | 2 | Start of Frame (SOF) | `0xAA 0x55` |
| 2 | **Length** | 1 | Length of Command + Payload | $1 + N$ |
| 3 | **Command** | 1 | Command ID | `0x01` (Write), `0x02` (Read), etc. |
| 4 to $4+(N-1)$ | **Payload** | $N$ | Payload bytes | Parameter values |
| $4+N$ | **Checksum** | 1 | 8-bit sum checksum | Sum of bytes from index 2 to $4+N-1$ modulo 256 |

### 2. Command IDs

* `0x01`: **WRITE_CONFIG** - Send parameters to write to ECU (Host $\rightarrow$ ECU).
* `0x02`: **READ_CONFIG** - Query configuration parameters from ECU (Host $\rightarrow$ ECU).
* `0x03`: **GET_STATUS** - Query general status from ECU (Host $\rightarrow$ ECU).
* `0x81`: **ACK** - Acknowledgment from ECU indicating successful command execution (ECU $\rightarrow$ Host).
* `0x82`: **NACK** - Negative Acknowledgment indicating error/rejection (ECU $\rightarrow$ Host).
* `0x83`: **STATUS_RESP** - Status payload (ECU $\rightarrow$ Host).
* `0x84`: **CONFIG_RESP** - Current configuration parameters payload (ECU $\rightarrow$ Host).

### 3. Configuration Payload Layout (for WRITE_CONFIG & CONFIG_RESP)

The configuration payload has a fixed size of 12 bytes:

| Byte Offset | Parameter | Size (Bytes) | Data Type | Description / Valid Values |
| :--- | :--- | :--- | :--- | :--- |
| 0 | **Node ID** | 1 | `uint8` | Unique ID of the ECU node (1 - 254) |
| 1 - 4 | **CAN Baudrate** | 4 | `uint32` (BE) | e.g. 125000, 250000, 500000, 1000000 |
| 5 - 8 | **UART Baudrate**| 4 | `uint32` (BE) | e.g. 9600, 19200, 38400, 57600, 115200 |
| 9 - 10| **Tx Interval**  | 2 | `uint16` (BE) | Periodic transmission interval in milliseconds (10 - 5000) |
| 11 | **Operating Mode**| 1 | `uint8` | 0: Idle, 1: Normal, 2: Listen-only, 3: Loopback |

*BE = Big Endian byte order.*

---

## Getting Started

You can run the platform either using **Docker Compose** (recommended for a quick start) or **Locally** (recommended for development).

### 1. Running with Docker Compose (Easy Mode)

**Prerequisites:** Docker and Docker Compose installed.

1. **Setup Environment Variables:**
   ```bash
   cp .env.example .env
   ```
2. **Start all services (Frontend, Backend, Database):**
   ```bash
   docker compose up -d --build
   ```
3. **Access the application:**
   - Frontend Dashboard: `http://localhost:5173`
   - Backend API Docs (Swagger UI): `http://localhost:8000/docs`
4. **Stop the services:**
   ```bash
   docker compose down
   ```

---

### 2. Running Locally (Development Mode)

If you want to edit code and see changes in real-time, it is best to run the services directly on your host machine.

**Prerequisites:** Python 3.10+, Node.js 18+, and a running PostgreSQL instance.

#### Step 1: Database Setup
Make sure you have a PostgreSQL server running locally. Update your `.env` file to match your local database credentials (e.g., `DATABASE_URL=postgresql://user:password@localhost:5432/ecu_db`).

*(Alternatively, you can just run the DB using Docker: `docker compose up -d db`)*

#### Step 2: Run the Backend (FastAPI)
Open a new terminal in the `backend/` directory:
```bash
cd backend
# Create and activate virtual environment (Windows)
python -m venv venv
.\venv\Scripts\activate
# (On macOS/Linux: source venv/bin/activate)

# Install dependencies
pip install -r requirements.txt

# Run the backend server with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
*The backend API will be available at `http://localhost:8000`.*

#### Step 3: Run the Frontend (React + Vite)
Open a new terminal in the `frontend/` directory:
```bash
cd frontend

# Install Node modules
npm install

# Start the Vite development server
npm run dev
```
*The frontend dashboard will be available at `http://localhost:5173`.*
