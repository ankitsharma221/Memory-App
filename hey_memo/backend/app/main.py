from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os

from app.core.database import init_db
from app.api import tasks, whatsapp
from app.scheduler.reminder_scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    start_scheduler()
    os.makedirs("audio_files", exist_ok=True)
    print("🧠 Hey Memo backend started!")
    yield
    # Shutdown
    stop_scheduler()


app = FastAPI(
    title="Hey Memo API",
    description="Your Jarvis-style personal memory assistant",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow Flutter app on any local port
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve generated audio files (for WhatsApp voice notes)
app.mount("/audio", StaticFiles(directory="audio_files"), name="audio")

# Routers
app.include_router(tasks.router)
app.include_router(whatsapp.router)


@app.get("/")
async def root():
    return {"message": "🧠 Hey Memo is alive!", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "ok"}
