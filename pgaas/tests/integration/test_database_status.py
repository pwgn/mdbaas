"""
Integration tests for the GET /databases/{name} status query flow.

These tests exercise the complete request path:
  HTTP request → FastAPI route → GetDatabaseStatusService → DatabaseInstance aggregate → Repository

External systems (database health check) are replaced with async mocks.

Unlike the contract tests — which stub the entire service — these tests
instantiate a real GetDatabaseStatusService, verifying the orchestration
logic, health check integration, and repository interactions.
"""

import pytest
from datetime import datetime, timezone
from uuid import uuid4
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
)
from src.application.services.get_database_status_service import GetDatabaseStatusService
from src.infrastructure.persistence.health_checker import HealthChecker


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def make_running_instance(name: str = "test-db") -> DatabaseInstance:
    """Build a RUNNING DatabaseInstance for tests (bypass state-transition invariants)."""
    now = datetime.now(timezone.utc)
    return DatabaseInstance(
        name=DatabaseName(name),
        id=uuid4(),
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


@pytest.fixture
def mock_infra():
    """Dictionary of mocked infrastructure adapters for status queries."""
    repo = AsyncMock()
    repo.find_by_name = AsyncMock(return_value=None)
    repo.save = AsyncMock()

    health_checker = AsyncMock(spec=HealthChecker)
    health_checker.check_health = AsyncMock(return_value=True)

    return {
        "repository": repo,
        "health_checker": health_checker,
    }


@pytest.fixture
def real_status_service(mock_infra) -> GetDatabaseStatusService:
    """Real GetDatabaseStatusService wired with mocked infrastructure."""
    return GetDatabaseStatusService(
        repository=mock_infra["repository"],
        health_checker=mock_infra["health_checker"],
    )


@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    """Guarantee dependency overrides are cleared after every test."""
    yield
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# T060: Happy-path — status query for a running database
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_status_query_returns_200_for_running_database(mock_infra, real_status_service):
    """
    Happy path: GET /databases/{name} returns 200 with status info.

    Verifies the complete path from HTTP request through the real
    GetDatabaseStatusService to the HTTP response.
    """
    instance = make_running_instance("my-app-db")
    mock_infra["repository"].find_by_name.return_value = instance
    app.dependency_overrides[get_status_service] = lambda: real_status_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases/my-app-db")

    assert response.status_code == 200
    data = response.json()

    assert data["name"] == "my-app-db"
    assert data["state"] == "running"
    assert data["connection_host"] == "postgres-my-app-db.postgres.default.svc.cluster.local"
    assert data["connection_port"] == 5432


@pytest.mark.asyncio
async def test_status_query_runs_health_check_and_includes_result(
    mock_infra, real_status_service
):
    """
    Verify the status query runs a health check and includes the result in the response.
    """
    instance = make_running_instance("test-db")
    mock_infra["repository"].find_by_name.return_value = instance
    mock_infra["health_checker"].check_health.return_value = True
    app.dependency_overrides[get_status_service] = lambda: real_status_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases/test-db")

    assert response.status_code == 200
    data = response.json()

    # Health check must have been run
    mock_infra["health_checker"].check_health.assert_called_once()

    # Health status must be included in response
    assert data["health_status"] is True
    assert data["last_health_check"] is not None


@pytest.mark.asyncio
async def test_status_query_persists_health_status_update(mock_infra, real_status_service):
    """
    Verify the updated health status is persisted after the status query.
    """
    instance = make_running_instance("test-db")
    mock_infra["repository"].find_by_name.return_value = instance
    app.dependency_overrides[get_status_service] = lambda: real_status_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.get("/databases/test-db")

    # Verify the repository saved the updated instance
    mock_infra["repository"].save.assert_called_once()
    saved_instance = mock_infra["repository"].save.call_args[0][0]
    assert saved_instance.health_status is not None


# ---------------------------------------------------------------------------
# T061: Not-found case — status query for non-existent database
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_status_query_returns_404_for_nonexistent_database(
    mock_infra, real_status_service
):
    """
    GET /databases/{name} → 404 when database does not exist.

    Verifies the complete path from HTTP request through the real service
    when the repository returns no result.
    """
    mock_infra["repository"].find_by_name.return_value = None
    app.dependency_overrides[get_status_service] = lambda: real_status_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases/does-not-exist")

    assert response.status_code == 404
    detail = response.json()["detail"]
    assert detail["error"] == "DatabaseNotFound"
    assert "does-not-exist" in detail["message"]


@pytest.mark.asyncio
async def test_status_query_404_does_not_call_health_checker(mock_infra, real_status_service):
    """
    Verify that the health checker is NOT called when the database is not found.
    """
    mock_infra["repository"].find_by_name.return_value = None
    app.dependency_overrides[get_status_service] = lambda: real_status_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.get("/databases/does-not-exist")

    mock_infra["health_checker"].check_health.assert_not_called()
