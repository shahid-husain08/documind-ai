import logging
from typing import Dict, Any
import httpx
from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from app.core.config import get_settings
from app.database.mongodb import mongodb

logger = logging.getLogger("documind.health")
router = APIRouter()


class LivenessResponse(BaseModel):
    status: str
    version: str


class ServiceHealth(BaseModel):
    database: str
    ollama: str
    embedding_engine: str


class ReadinessResponse(BaseModel):
    status: str
    services: ServiceHealth
    ollama_model: str
    embedding_model: str
    version: str


async def check_ollama_status(base_url: str) -> str:
    """Checks Ollama daemon reachability via an async GET with a bounded 2.0s timeout."""
    try:
        ollama_url = f"{base_url.rstrip('/')}/api/tags"
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(ollama_url)
            if resp.status_code == 200:
                return "CONNECTED"
            return "DEGRADED"
    except Exception:
        return "DISCONNECTED"


async def check_readiness_status() -> Dict[str, Any]:
    """Inspects external dependencies asynchronously with bounded timeouts.
    
    Does NOT load or download AI models into RAM during execution.
    """
    settings = get_settings()
    services = {
        "database": "DISCONNECTED",
        "ollama": "DISCONNECTED",
        "embedding_engine": "READY",
    }

    # 1. MongoDB Async Ping (bounded timeout)
    try:
        ping_res = await mongodb.ping(timeout_ms=3000)
        if ping_res.get("status") == "ok":
            services["database"] = "CONNECTED"
        else:
            services["database"] = "DISCONNECTED"
    except Exception as e:
        logger.warning("Readiness probe database check error: %s", type(e).__name__)
        services["database"] = "DISCONNECTED"

    # 2. Ollama Local Daemon Check (bounded 2.0s timeout)
    services["ollama"] = await check_ollama_status(settings.OLLAMA_BASE_URL)

    # 3. Embedding Engine Status (Lightweight configuration check only)
    # Does NOT call TextEmbedding or download ONNX weights
    if settings.EMBEDDING_DIMENSIONS == 384 and (settings.FALLBACK_EMBEDDING_MODEL or settings.EMBEDDING_MODEL):
        services["embedding_engine"] = "READY"
    else:
        services["embedding_engine"] = "NOT_CONFIGURED"

    is_ready = services["database"] == "CONNECTED"
    overall_status = "READY" if is_ready else "DEGRADED"

    return {
        "is_ready": is_ready,
        "payload": {
            "status": overall_status,
            "services": services,
            "ollama_model": settings.OLLAMA_MODEL,
            "embedding_model": settings.FALLBACK_EMBEDDING_MODEL,
            "version": settings.VERSION,
        },
    }


@router.get("/health", response_model=LivenessResponse, summary="Application Liveness Probe")
async def liveness_probe() -> Dict[str, str]:
    """Lightweight in-memory liveness check (< 10ms).
    
    Confirms FastAPI application process is up and receiving traffic without external I/O.
    """
    settings = get_settings()
    return {
        "status": "UP",
        "version": settings.VERSION,
    }


@router.get("/ready", response_model=ReadinessResponse, summary="Application Readiness Probe")
async def readiness_probe(response: Response) -> Dict[str, Any]:
    """Readiness probe checking database and local daemon responsiveness."""
    check = await check_readiness_status()
    if not check["is_ready"]:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return check["payload"]


@router.get(
    "/system/health",
    response_model=ReadinessResponse,
    summary="Detailed System Health (API Contract Alias)",
)
async def system_health_alias(response: Response) -> Dict[str, Any]:
    """Alias for readiness probe conforming to API documentation specification."""
    check = await check_readiness_status()
    payload = check["payload"]
    if check["is_ready"]:
        payload["status"] = "HEALTHY"
    else:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        payload["status"] = "UNHEALTHY"
    return payload
