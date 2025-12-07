"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.browser.manager import browser_manager
from src.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle - start/stop browser."""
    await browser_manager.start()
    yield
    await browser_manager.stop()


app = FastAPI(
    title=settings.app_name,
    description="Unified dashboard for Vinted and Wallapop",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "app": settings.app_name}


@app.get("/auth/status")
async def auth_status():
    """Check authentication status for all platforms."""
    return {
        "vinted": browser_manager.has_session("vinted"),
        "wallapop": browser_manager.has_session("wallapop"),
    }
