# ECU Config Platform - Backend

This is the backend service for the **ECU Config Platform**, built with a modern Python stack. It provides RESTful APIs to manage ECU configurations, process nested commands via UART, and maintain connection states.

## 🚀 Tech Stack
- **Framework:** [FastAPI](https://fastapi.tiangolo.com/)
- **Database ORM:** [SQLModel](https://sqlmodel.tiangolo.com/) (SQLAlchemy + Pydantic)
- **Database Engine:** PostgreSQL
- **Data Validation:** Pydantic V2
- **Hardware Communication:** pyserial (UART)
- **Server:** Uvicorn

## 📁 Architecture (Clean Architecture)
The project strictly follows a layered architecture to ensure separation of concerns:

```text
backend/
├── app/
│   ├── api/v1/         # API Routes (Controllers) - handles HTTP requests/responses
│   ├── services/       # Business Logic - handles validation and orchestrates tasks
│   ├── repositories/   # Data Access Layer - handles all Database queries (SQLModel)
│   ├── models/         # Database Schema definitions (table=True)
│   ├── dtos/           # Data Transfer Objects (Pydantic validation schemas)
│   ├── db/             # Database connection and session management
│   └── main.py         # FastAPI application entry point
```

## ⚙️ Prerequisites
- Python 3.11+
- PostgreSQL database running locally or via Docker

## 🛠️ Local Setup & Execution

1. **Install dependencies:**
   Navigate to the `backend` directory and install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment Variables:**
   By default, the application connects to a PostgreSQL database. Ensure you have the `DATABASE_URL` environment variable set.
   ```bash
   export DATABASE_URL="postgresql://postgres:postgres_password@localhost:5432/ecu_config"
   ```
   *(Note: If using Docker Compose, the database hostname might be `db` instead of `localhost`)*

3. **Run the Development Server:**
   Start the FastAPI application with auto-reload enabled:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

4. **Database Initialization:**
   Upon starting the server, the `lifespan` event automatically triggers `init_db()`, which safely inspects and creates the required database tables (`TxCommand`, `Payload`, `PayloadOption`, etc.) if they do not exist.

## 🐳 Running with Docker

You can easily containerize and run the backend using the provided Dockerfile.

```bash
# Build the image
docker build -t ecu-backend .

# Run the container
docker run -p 8000:8000 -e DATABASE_URL="postgresql://user:pass@host:5432/db" ecu-backend
```

## 📖 API Documentation

FastAPI automatically generates interactive API documentation. Once the server is running, you can explore and test the endpoints directly from your browser:

- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

## 🔧 Key Features
- **Nested Data Syncing:** Supports deep creation and updating of nested configurations (Command -> Payloads -> Options) without aggressive row deletion, preserving audit histories.
- **N+1 Query Prevention:** Utilizes `selectinload` to efficiently join related tables.
- **CORS Enabled:** Ready to be consumed by any modern Frontend (React/Vite).
