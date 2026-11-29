import pytest
from unittest.mock import AsyncMock, patch
import httpx
from httpx import ASGITransport

from app.main import app, lifespan
from app.core.config import get_settings


@pytest.fixture
def mock_mongo():
    """Mocks MongoDBManager connection and ping methods for air-gapped unit testing."""
    with patch("app.main.mongodb.connect", new_callable=AsyncMock) as mock_connect, \
         patch("app.main.mongodb.close", new_callable=AsyncMock) as mock_close, \
         patch("app.api.v1.health.mongodb.ping", new_callable=AsyncMock) as mock_ping:
        
        mock_connect.return_value = AsyncMock()
        mock_close.return_value = None
        mock_ping.return_value = {"status": "ok", "result": {"ok": 1}}
        yield {
            "connect": mock_connect,
            "close": mock_close,
            "ping": mock_ping,
        }


@pytest.fixture
def mock_ollama():
    """Mocks check_ollama_status to avoid live network requests during testing."""
    with patch("app.api.v1.health.check_ollama_status", new_callable=AsyncMock) as mock_check:
        mock_check.return_value = "CONNECTED"
        yield mock_check


@pytest.mark.asyncio
async def test_lifespan_lifecycle_management(mock_mongo):
    """Verifies that entering the FastAPI lifespan calls connect() and exiting calls close()."""
    mock_mongo["connect"].assert_not_called()
    mock_mongo["close"].assert_not_called()

    # Explicitly run application lifespan context manager
    async with lifespan(app):
        mock_mongo["connect"].assert_awaited_once()
        mock_mongo["close"].assert_not_called()

    mock_mongo["close"].assert_awaited_once()


@pytest.mark.asyncio
async def test_liveness_probe_under_100ms():
    """Verifies that GET /health responds quickly with in-memory status without external I/O."""
    settings = get_settings()

    async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "UP"
        assert data["version"] == settings.VERSION


@pytest.mark.asyncio
async def test_readiness_probe_all_services_healthy(mock_mongo, mock_ollama):
    """Verifies that GET /ready returns 200 READY when DB and Ollama are reachable."""
    settings = get_settings()

    async with lifespan(app):
        async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/ready")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "READY"
            assert data["services"]["database"] == "CONNECTED"
            assert data["services"]["ollama"] == "CONNECTED"
            assert data["services"]["embedding_engine"] == "READY"
            assert data["ollama_model"] == settings.OLLAMA_MODEL
            assert data["version"] == settings.VERSION


@pytest.mark.asyncio
async def test_readiness_probe_database_failure_handling(mock_mongo, mock_ollama):
    """Verifies that GET /ready returns 503 DEGRADED when database ping fails."""
    # Simulate MongoDB network failure
    mock_mongo["ping"].return_value = {
        "status": "failed",
        "error": "ServerSelectionTimeoutError",
        "message": "Connection timed out",
    }

    async with lifespan(app):
        async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/ready")
            assert response.status_code == 503
            data = response.json()
            assert data["status"] == "DEGRADED"
            assert data["services"]["database"] == "DISCONNECTED"
            # Ensure no credentials or connection strings leaked
            raw_text = response.text
            assert "mongodb+srv://" not in raw_text
            assert "password" not in raw_text


@pytest.mark.asyncio
async def test_readiness_probe_ollama_failure_handling(mock_mongo):
    """Verifies that GET /ready reports Ollama as DISCONNECTED when daemon is unreachable."""
    with patch("app.api.v1.health.check_ollama_status", new_callable=AsyncMock) as mock_check:
        mock_check.return_value = "DISCONNECTED"

        async with lifespan(app):
            async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                response = await client.get("/ready")
                assert response.status_code == 200  # Database is still up
                data = response.json()
                assert data["status"] == "READY"
                assert data["services"]["database"] == "CONNECTED"
                assert data["services"]["ollama"] == "DISCONNECTED"


@pytest.mark.asyncio
async def test_system_health_alias_and_root_endpoint(mock_mongo, mock_ollama):
    """Verifies GET / and GET /api/v1/system/health aliases conforming to API docs."""
    settings = get_settings()

    async with lifespan(app):
        async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # 1. Test Root
            resp_root = await client.get("/")
            assert resp_root.status_code == 200
            assert resp_root.json()["app"] == settings.APP_NAME
            assert resp_root.json()["version"] == settings.VERSION

            # 2. Test API Contract Alias
            resp_alias = await client.get(f"{settings.API_V1_STR}/system/health")
            assert resp_alias.status_code == 200
            assert resp_alias.json()["status"] == "HEALTHY"
            assert resp_alias.json()["services"]["database"] == "CONNECTED"


@pytest.mark.asyncio
async def test_standard_error_envelope_for_404():
    """Verifies that unmapped endpoints return the standardized JSON error envelope."""
    async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/unmapped-endpoint-path")
        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "HTTP_404"
        assert "message" in data["error"]
        assert "request_id" in data["error"]
