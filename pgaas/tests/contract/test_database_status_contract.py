"""
Contract tests for GET /databases/{name} endpoint.

Verifies that the database status endpoint conforms to the OpenAPI
specification (contracts/openapi.yaml) and returns the expected
response structure, status codes, and field types.
"""

import uuid
import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock

from httpx import AsyncClient, ASGITransport

from src.presentation.api.main import app
from src.presentation.api.routes.databases import get_status_service
from src.domain.model.database_instance import DatabaseInstance
from src.domain.model.value_objects import (
    DatabaseName,
    DatabaseState,
    DatabaseCredentials,
    ConnectionInfo,
    HealthStatus,
)
from src.application.services.get_database_status_service import DatabaseNotFoundError


def make_running_instance(name: str = "test-db") -> DatabaseInstance:
    """Build a fully running DatabaseInstance for test fixtures."""
    now = datetime.now(timezone.utc)
    return DatabaseInstance(
        name=DatabaseName(name),
        id=uuid.uuid4(),
        state=DatabaseState.RUNNING,
        credentials=DatabaseCredentials(
            username="user_abc123",
            password="<hashed-not-returned-credentials-x>",
        ),
        connection_info=ConnectionInfo(
            host=f"postgres-{name}.postgres.default.svc.cluster.local",
            port=5432,
            database="postgres",
        ),
        created_at=now,
        updated_at=now,
    )


@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    """Guarantee dependency overrides are cleared after every test."""
    yield
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Success path (200 OK)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_database_status_returns_200_with_all_required_fields():
    """GET /databases/{name} → 200 with every field required by the OpenAPI spec."""
    mock_service = AsyncMock()
    mock_service.get_status.return_value = make_running_instance("my-app-db")
    app.dependency_overrides[get_status_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases/my-app-db")

    assert response.status_code == 200
    data = response.json()

    # Required fields per DatabaseStatusResponse schema
    required_fields = (
        "id", "name", "state", "created_at", "updated_at",
        "connection_host", "connection_port",
    )
    for field in required_fields:
        assert field in data, f"Required field '{field}' missing from response"

    assert data["name"] == "my-app-db"
    assert data["state"] == "running"
    assert data["connection_port"] == 5432


@pytest.mark.asyncio
async def test_get_database_status_id_is_valid_uuid():
    """GET /databases/{name} → id field must be a valid UUID."""
    mock_service = AsyncMock()
    mock_service.get_status.return_value = make_running_instance("test-db")
    app.dependency_overrides[get_status_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases/test-db")

    uuid.UUID(response.json()["id"])


@pytest.mark.asyncio
async def test_get_database_status_state_is_valid_enum_value():
    """GET /databases/{name} → state must be one of the OpenAPI enum values."""
    valid_states = {"provisioning", "running", "error", "stopped"}
    mock_service = AsyncMock()
    mock_service.get_status.return_value = make_running_instance("test-db")
    app.dependency_overrides[get_status_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases/test-db")

    assert response.json()["state"] in valid_states


@pytest.mark.asyncio
async def test_get_database_status_does_not_include_credentials():
    """GET /databases/{name} → response must NOT include password (security)."""
    mock_service = AsyncMock()
    mock_service.get_status.return_value = make_running_instance("test-db")
    app.dependency_overrides[get_status_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases/test-db")

    data = response.json()
    # Password must NOT be present in status response
    assert "password" not in data
    # username also not in status response (only connection_host/port)
    assert "username" not in data


@pytest.mark.asyncio
async def test_get_database_status_content_type_is_json():
    """GET /databases/{name} → Content-Type must be application/json."""
    mock_service = AsyncMock()
    mock_service.get_status.return_value = make_running_instance("test-db")
    app.dependency_overrides[get_status_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases/test-db")

    assert "application/json" in response.headers["content-type"]


# ---------------------------------------------------------------------------
# Error paths (4xx)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_database_status_returns_404_for_unknown_name():
    """GET /databases/{name} → 404 when database does not exist."""
    mock_service = AsyncMock()
    mock_service.get_status.side_effect = DatabaseNotFoundError("unknown-db")
    app.dependency_overrides[get_status_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases/unknown-db")

    assert response.status_code == 404
    detail = response.json()["detail"]
    assert detail["error"] == "DatabaseNotFound"


@pytest.mark.asyncio
async def test_get_database_status_404_includes_database_name():
    """GET /databases/{name} → 404 detail includes the requested database name."""
    mock_service = AsyncMock()
    mock_service.get_status.side_effect = DatabaseNotFoundError("missing-db")
    app.dependency_overrides[get_status_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases/missing-db")

    assert response.status_code == 404
    detail = response.json()["detail"]
    assert "missing-db" in detail["message"]
