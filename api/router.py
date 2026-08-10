from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from api.endpoints import api_v1_router

app = FastAPI(
    title="Education CRM Backend REST API",
    description="Unified Backend REST API for Education CRM Bot, Web Mini-Apps, and Admin Interfaces.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Enable CORS for all origins so team web/frontend apps can connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_v1_router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "status": "online",
        "service": "Education CRM Backend REST API",
        "version": "1.0.0",
        "documentation": "/docs",
    }
