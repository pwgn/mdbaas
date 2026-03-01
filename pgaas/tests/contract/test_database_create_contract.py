"""
Contract tests for POST /databases endpoint.

Verifies that the database creation endpoint conforms to the OpenAPI
specification (contracts/openapi.yaml) and returns the expected
response structure, status codes, and field types.
"""

import uuid
import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock

from httpx import AsyncClient, ASGITransport

from src.presentation.api.main import app
from src.presentation.api.routes.databases import get_provision_service
from src.domain.model.database_instance import DatabaseInstance
from src.domain.model.value_objects import (
    DatabaseName,
    DatabaseState,
    DatabaseCredentials,
    ConnectionInfo,
)
from src.application.services.provision_database_service import (
    DatabaseAlreadyExistsError,
    ProvisioningFailedError,
)


def make_provisioned_instance(name: str = "test-db") -> DatabaseInstance:
    """Build a fully provisioned DatabaseInstance for test fixtures.

    Uses the reconstitution constructor (all fields explicit) to bypass
    the state-transition invariants — this is the same pattern used by
    the repository when loading from the database.
    """
    now = datetime.now(timezone.utc)
    return DatabaseInstance(
        name=DatabaseName(name),
        id=uuid.uuid4(),
        state=DatabaseState.RUNNING,
        credentials=DatabaseCredentials(
            username="user_abc123",
            password="SecureP@ssw0rd1234567890123456789",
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
# Success path
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_database_returns_201_with_all_required_fields():
    """POST /databases → 201 with every field required by the OpenAPI spec."""
    mock_service = AsyncMock()
    mock_service.provision.return_value = make_provisioned_instance("my-app-db")
    app.dependency_overrides[get_provision_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "my-app-db"})

    assert response.status_code == 201
    data = response.json()

    # Top-level required fields (CreateDatabaseResponse schema)
    for field in ("id", "name", "state", "created_at", "connection_info"):
        assert field in data, f"Required field '{field}' missing from response"

    assert data["name"] == "my-app-db"
    assert data["state"] == "running"

    # ConnectionInfo required fields
    conn = data["connection_info"]
    for field in ("host", "port", "database", "username", "password"):
        assert field in conn, f"Required connection_info field '{field}' missing"

    assert conn["port"] == 5432
    assert conn["database"] == "postgres"


@pytest.mark.asyncio
async def test_create_database_id_is_valid_uuid():
    """POST /databases → id field must be a valid UUID (format: uuid)."""
    mock_service = AsyncMock()
    mock_service.provision.return_value = make_provisioned_instance("test-db")
    app.dependency_overrides[get_provision_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "test-db"})

    # uuid.UUID() raises ValueError if the string is not a valid UUID
    uuid.UUID(response.json()["id"])


@pytest.mark.asyncio
async def test_create_database_state_is_valid_enum_value():
    """POST /databases → state must be one of the OpenAPI enum values."""
    valid_states = {"provisioning", "running", "error", "stopped"}
    mock_service = AsyncMock()
    mock_service.provision.return_value = make_provisioned_instance("test-db")
    app.dependency_overrides[get_provision_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "test-db"})

    assert response.json()["state"] in valid_states


@pytest.mark.asyncio
async def test_create_database_content_type_is_json():
    """POST /databases → Content-Type must be application/json."""
    mock_service = AsyncMock()
    mock_service.provision.return_value = make_provisioned_instance("test-db")
    app.dependency_overrides[get_provision_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "test-db"})

    assert "application/json" in response.headers["content-type"]


# ---------------------------------------------------------------------------
# Validation errors (4xx)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_database_returns_422_for_name_too_short():
    """POST /databases → 422 when name is shorter than 3 characters.

    Note: The service dependency must be overridden because FastAPI resolves
    all dependencies (including DB session) before Pydantic validates the body.
    """
    mock_service = AsyncMock()
    app.dependency_overrides[get_provision_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "ab"})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_database_returns_422_for_name_too_long():
    """POST /databases → 422 when name exceeds 63 characters."""
    mock_service = AsyncMock()
    app.dependency_overrides[get_provision_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "a" * 64})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_database_returns_422_when_name_field_missing():
    """POST /databases → 422 when the required 'name' field is absent."""
    mock_service = AsyncMock()
    app.dependency_overrides[get_provision_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_database_returns_409_for_duplicate_name():
    """POST /databases → 409 when a database with that name already exists."""
    mock_service = AsyncMock()
    mock_service.provision.side_effect = DatabaseAlreadyExistsError("existing-db")
    app.dependency_overrides[get_provision_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "existing-db"})

    assert response.status_code == 409
    detail = response.json()["detail"]
    assert detail["error"] == "DuplicateDatabaseName"


# ---------------------------------------------------------------------------
# Server errors (5xx)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_database_returns_500_on_provisioning_failure():
    """POST /databases → 500 with ProvisioningFailed error code when K8s fails."""
    mock_service = AsyncMock()
    mock_service.provision.side_effect = ProvisioningFailedError(
        "test-db", "StatefulSet creation failed: quota exceeded"
    )
    app.dependency_overrides[get_provision_service] = lambda: mock_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "test-db"})

    assert response.status_code == 500
    detail = response.json()["detail"]
    assert detail["error"] == "ProvisioningFailed"
