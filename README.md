# ECU Configuration Platform over UART

This project provides a web platform for configuring Electronic Control Units (ECUs) over a UART connection. The stack consists of a React (Vite + TypeScript) frontend, a Python (FastAPI) backend, and a PostgreSQL database.

> 🌟 **Core Feature:** This system is highly dynamic. Instead of hardcoding byte arrays, users can visually define **TxCommands** (Transmit Commands) with custom payload slices, byte sizes, and types. The backend also supports **RxCommands** (Receive Telemetry Commands) with nested payloads, options, and bitfields, then decodes incoming telemetry streams according to those schemas in real time.

---

## Getting Started

You can run the platform either using **Docker Compose** (recommended for a quick start) or **Locally** (recommended for development).

> 🧪 **No ECU hardware?** There is no mock transport in the backend, and there never should be — the
> backend always talks to a real serial port through `UartClient`. To run without a board, fake the
> *port* rather than the code: on Linux/WSL, `socat` pairs two PTYs (`/tmp/ttyV0` ↔ `/tmp/ttyV1`), the
> backend connects to one end and a local script plays the ECU on the other. That way every byte still
> goes through the exact code path that will drive real hardware. Those local dev scripts are not
> committed to this repo.

### 1. Running with Docker Compose (Easy Mode)

**Prerequisites:** Docker and Docker Compose installed.

1. **Setup Environment Variables:**
   ```bash
   cp .env.example .env
   ```
2. **Start the Backend and Database:**
   ```bash
   docker compose up -d --build
   ```
3. **Access the application:**
   - Backend API Docs (Swagger UI): `http://localhost:8000/docs`
   - Frontend Dashboard: run the frontend locally with `npm run dev` from `frontend/`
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

---

## Hardware Connection Guide (UART/COM Ports in Docker)

When developing IoT or hardware-based applications with Docker, establishing a connection to physical UART/COM ports requires special consideration depending on your Operating System.

### 🐧 For Linux (Ubuntu, Raspberry Pi, etc.)
If you are running Docker natively on Linux, the setup is **automatic**. 
Our `docker-compose.yml` is already configured with `privileged: true` and maps the entire device tree (`volumes: ["/dev:/dev"]`). 
This means the Backend container will automatically see physical ports like `/dev/ttyUSB0` or `/dev/ttyACM0` just as your host machine does.

### 🪟 For Windows (WSL2 / Docker Desktop)
Docker Desktop on Windows uses a virtualized Linux kernel (WSL2 or Hyper-V). As a result, the `/dev:/dev` mount will **NOT** pass your physical Windows `COM` ports (e.g., `COM3`, `COM4`) into the container.

To successfully connect to your ECU while working on Windows, you have 3 options:

**Option A: Run Backend Natively (Highly Recommended for Development)**
The easiest and most reliable way during development is to run the Backend directly on Windows without Docker.
1. Run only the Database via Docker: `docker-compose up -d db`
2. Start the Backend via Python on your Windows Terminal (see *Running Locally* above).
Because the Backend is running on the host OS, it can perfectly discover and connect to `COM3` natively with zero latency.

**Option B: Pass USB to WSL2 using usbipd-win**
If you strictly want to run the Backend inside Docker:
1. Install [usbipd-win](https://github.com/dorssel/usbipd-win) on Windows.
2. Plug in your USB-to-UART adapter.
3. Open CMD as Administrator and bind/attach the device to WSL2:
   ```cmd
   usbipd list
   usbipd bind --busid <BUS_ID>
   usbipd attach --wsl --busid <BUS_ID>
   ```
4. Now, WSL2 (and your Docker container) will recognize the hardware as `/dev/ttyUSB0`.

**Option C: Serial-over-LAN (RFC2217 TCP Bridge)**
Run a TCP bridge tool directly on Windows to expose `COM3` to a local TCP port, then configure the Backend in Docker to connect to `socket://host.docker.internal:PORT` instead of a physical COM port.
