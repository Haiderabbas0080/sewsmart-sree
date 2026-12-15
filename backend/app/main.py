"""SewSmart v1.0 — FastAPI application entry point."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .database import Base, engine
from .routers import auth, chat, designs, orders, reviews, tailors

ROOT = Path(__file__).resolve().parents[2]
UPLOADS = ROOT / "uploads"
UPLOADS.mkdir(exist_ok=True)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="SewSmart v1.0", version="1.0")

ROUTERS = [auth.router, tailors.router, designs.router, orders.router, chat.router, reviews.router]
for r in ROUTERS:
    app.include_router(r)

app.mount("/uploads", StaticFiles(directory=UPLOADS), name="uploads")
app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
