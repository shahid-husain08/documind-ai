import logging
import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import get_settings
from app.database.mongodb import mongodb
from app.api.v1 import api_v1_router
from app.api.v1.health import liveness_probe, readiness_probe

# Configure application logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("documind.app")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manages the startup and graceful shutdown lifecycle of the application.
    
    Initializes the asynchronous database connection pool on startup
    and ensures clean connection closure on termination.
    """
    settings = get_settings()
    logger.info("Starting up %s (v%s) in '%s' environment...", settings.APP_NAME, settings.VERSION, settings.ENVIRONMENT)

    # 1. Startup: Initialize AsyncMongoClient
    try:
        await mongodb.connect()
        logger.info("AsyncMongoClient connected successfully to %s", settings.DATABASE_NAME)
    except Exception as e:
        logger.warning("MongoDB connection could not be established on startup: %s", type(e).__name__)

    yield

    # 2. Shutdown: Gracefully close AsyncMongoClient
    logger.info("Shutting down %s...", settings.APP_NAME)
    try:
        await mongodb.close()
        logger.info("AsyncMongoClient closed cleanly.")
    except Exception as e:
        logger.error("Error closing AsyncMongoClient during shutdown: %s", type(e).__name__)


def create_application() -> FastAPI:
    """Application factory for DocuMind AI."""
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.VERSION,
        description="Enterprise Document Intelligence & Conversational RAG Platform API",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        lifespan=lifespan,
    )

    # Configure CORS Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Standard Exception Handler for HTTPException
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        request_id = request.headers.get("X-Request-ID", f"req_{uuid.uuid4().hex[:12]}")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": f"HTTP_{exc.status_code}",
                    "message": exc.detail if isinstance(exc.detail, str) else str(exc.detail),
                    "details": {},
                    "request_id": request_id,
                }
            },
        )

    # Generic Exception Handler to prevent stack trace leaks
    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        request_id = request.headers.get("X-Request-ID", f"req_{uuid.uuid4().hex[:12]}")
        logger.error("Unhandled exception for request %s: %s", request_id, str(exc), exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected internal server error occurred. Please try again later.",
                    "details": {},
                    "request_id": request_id,
                }
            },
        )

    # Root Level Liveness & Readiness Routes
    app.add_api_route("/health", liveness_probe, methods=["GET"], tags=["Health & Probes"])
    app.add_api_route("/ready", readiness_probe, methods=["GET"], tags=["Health & Probes"])

    # Root Landing Info
    @app.get("/", tags=["System"])
    async def root_info():
        return {
            "app": settings.APP_NAME,
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT,
            "docs": "/docs",
            "health": "/health",
            "ready": "/ready",
        }

    # Mount API v1 Router
    app.include_router(api_v1_router, prefix=settings.API_V1_STR)

    return app


app = create_application()
