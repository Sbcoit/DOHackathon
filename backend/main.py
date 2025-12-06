from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from pathlib import Path

from backend.config import settings
from backend.models.database import init_db
from backend.api import main as main_api
from backend.api import mini_ebay
from backend.api import mini_ebay_ui

# Initialize database (db directory is created in config.py)
init_db(settings.database_url)

app = FastAPI(
    title="ShadowBid API",
    description="Multi-agent negotiation platform",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for product images
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Include routers
app.include_router(main_api.router, prefix="/api", tags=["main"])
app.include_router(mini_ebay.router, prefix="/api/mini-ebay", tags=["mini-ebay"])
app.include_router(mini_ebay_ui.router, tags=["ui"])


@app.get("/")
def root():
    return {"message": "ShadowBid API", "status": "running"}


@app.get("/health")
def health():
    return {"status": "healthy"}
