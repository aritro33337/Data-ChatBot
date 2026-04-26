"""FastAPI application entry point."""

import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

# Ensure backend/ is on the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import get_settings
from logging_config import setup_logging, get_logger
from middleware.rate_limiter import limiter
from api.router import router

# Initialize logging before anything else
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    logger.info("Starting Data-ChatBot backend...")
    settings = get_settings()  # Validate settings eagerly on startup
    logger.info("Configuration loaded. CORS origins: %s", settings.ALLOWED_ORIGINS)
    yield
    logger.info("Shutting down Data-ChatBot backend.")


def create_app() -> FastAPI:
    """Application factory."""
    settings = get_settings()

    app = FastAPI(
        title="Data-ChatBot API",
        description="AI-powered natural language data query system",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # ─── Rate Limiter ─────────────────────────────────────────────────
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # ─── CORS Middleware (restricted origins) ─────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Authorization", "x-api-key"],
    )

    # ─── Global Exception Handlers ────────────────────────────────────
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """Catch-all handler — never expose internals."""
        logger.error("Unhandled exception: %s", str(exc))
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected error occurred. Please try again later."},
        )

    @app.exception_handler(422)
    async def validation_exception_handler(request: Request, exc):
        """Return clean validation errors."""
        return JSONResponse(
            status_code=400,
            content={"detail": "Invalid input. Please check your request and try again."},
        )

    @app.get("/health")
    async def root_health_check():
        """Root health check required by demo specification."""
        return {"status": "ok"}

    # ─── Routes ───────────────────────────────────────────────────────
    app.include_router(router)

    return app


app = create_app()
