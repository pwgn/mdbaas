"""
Contract tests for GET /databases endpoint.

Verifies that the database list endpoint conforms to the OpenAPI
specification (contracts/openapi.yaml) and returns the expected
response structure, status codes, and field types.
"""

import uuid
import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock

from httpx import AsyncClient, ASGITransport

from src.presentation.api.main import app
from src.presentation.api.routes.databases import get_list_service
from src.domain.model.database_instance import DatabaseInstance
from src.domain.model.value_objects import (
    DatabaseName,
    DatabaseState,
    DatabaseCredentials,
    ConnectionInfo,
)


def make_running_instance(name: str) -> DatabaseInstance:
    """Build a RUNNING DatabaseInstance for test fixtures."""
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
async def test_list_databases_returns_200_with_required_structure():
    """GET /databases → 200 with databases array and total count per OpenAPI spec."""
    mock_service = AsyncMock()
    mock_service.list_all.return_value = [make_running_instance("my-app-db")]
    app.dependency_overrides[get_list_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases")

    assert response.status_code == 200
    data = response.json()

    assert "databases" in data, "Required field 'databases' missing from response"
    assert "total" in data, "Required field 'total' missing from response"
    assert isinstance(data["databases"], list)
    assert isinstance(data["total"], int)


@pytest.mark.asyncio
async def test_list_databases_total_matches_count():
    """GET /databases → total field matches len(databases)."""
    mock_service = AsyncMock()
    mock_service.list_all.return_value = [
        make_running_instance("db-one"),
        make_running_instance("db-two"),
    ]
    app.dependency_overrides[get_list_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases")

    data = response.json()
    assert data["total"] == len(data["databases"])
    assert data["total"] == 2


@pytest.mark.asyncio
async def test_list_databases_each_item_has_required_fields():
    """GET /databases → each DatabaseSummary has required fields per OpenAPI spec."""
    mock_service = AsyncMock()
    mock_service.list_all.return_value = [make_running_instance("my-app-db")]
    app.dependency_overrides[get_list_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases")

    data = response.json()
    assert len(data["databases"]) == 1
    item = data["databases"][0]

    for field in ("id", "name", "state", "created_at"):
        assert field in item, f"Required DatabaseSummary field '{field}' missing"

    assert item["name"] == "my-app-db"
    assert item["state"] == "running"
    # ID must be a valid UUID
    uuid.UUID(item["id"])


@pytest.mark.asyncio
async def test_list_databases_does_not_include_credentials():
    """GET /databases → response items must NOT include credentials."""
    mock_service = AsyncMock()
    mock_service.list_all.return_value = [make_running_instance("test-db")]
    app.dependency_overrides[get_list_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases")

    item = response.json()["databases"][0]
    assert "password" not in item
    assert "username" not in item


@pytest.mark.asyncio
async def test_list_databases_returns_empty_list():
    """GET /databases → 200 with empty list and total=0 when no databases exist."""
    mock_service = AsyncMock()
    mock_service.list_all.return_value = []
    app.dependency_overrides[get_list_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases")

    assert response.status_code == 200
    data = response.json()
    assert data["databases"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_list_databases_state_is_valid_enum_value():
    """GET /databases → each item's state must be a valid enum value."""
    valid_states = {"provisioning", "running", "error", "stopped"}
    mock_service = AsyncMock()
    mock_service.list_all.return_value = [make_running_instance("test-db")]
    app.dependency_overrides[get_list_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases")

    for item in response.json()["databases"]:
        assert item["state"] in valid_states
