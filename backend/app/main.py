from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.db.session import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="ECU Config Platform API",
    description="API for ECU configuration platform via UART",
    version="1.0.0",
    lifespan=lifespan
)

# Allow Frontend (React/Vite) to call the API without CORS issues
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, replace with the specific Frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all API Routes to the application
app.include_router(api_router, prefix="/api/v1")

@app.get("/")
def root():
    return {"message": "Welcome to ECU Config Platform API."}
