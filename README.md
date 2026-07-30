# ECU Configuration Platform over UART

This project provides a complete web platform for configuring Electronic Control Units (ECUs) over a UART connection. The stack consists of a React (Vite + TypeScript) frontend, a Python (FastAPI) backend, and a PostgreSQL database, all containerized with Docker.

> 🌟 **Core Feature:** This system is highly dynamic. Instead of hardcoding byte arrays, users can visually define any **TxCommand** (Transmit Command) with custom Payload slices, byte sizes, and types directly through the web UI. The backend automatically constructs the byte stream according to your defined schema.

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
