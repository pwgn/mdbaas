"""
Integration tests for the GET /databases list endpoint.

These tests exercise the complete request path:
  HTTP request → FastAPI route → ListDatabasesService → Repository

External systems are replaced with async mocks.
"""

import pytest
from datetime import datetime, timezone
from uuid import uuid4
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
from src.application.services.list_databases_service import ListDatabasesService


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def make_running_instance(name: str) -> DatabaseInstance:
    """Build a RUNNING DatabaseInstance for tests."""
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
    """Dictionary of mocked infrastructure adapters for list operations."""
    repo = AsyncMock()
    repo.find_all = AsyncMock(return_value=[])
    return {"repository": repo}


@pytest.fixture
def real_list_service(mock_infra) -> ListDatabasesService:
    """Real ListDatabasesService wired with mocked repository."""
    return ListDatabasesService(repository=mock_infra["repository"])


@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    """Guarantee dependency overrides are cleared after every test."""
    yield
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# T072: Happy-path — listing multiple databases
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_returns_200_with_multiple_databases(mock_infra, real_list_service):
    """
    GET /databases → 200 with all databases in the list.

    Verifies the complete path from HTTP request through the real
    ListDatabasesService to the HTTP response.
    """
    instances = [
        make_running_instance("db-alpha"),
        make_running_instance("db-beta"),
        make_running_instance("db-gamma"),
    ]
    mock_infra["repository"].find_all.return_value = instances
    app.dependency_overrides[get_list_service] = lambda: real_list_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert len(data["databases"]) == 3
    names = {item["name"] for item in data["databases"]}
    assert names == {"db-alpha", "db-beta", "db-gamma"}


@pytest.mark.asyncio
async def test_list_delegates_to_repository_find_all(mock_infra, real_list_service):
    """
    Verify the service calls find_all on the repository exactly once.
    """
    mock_infra["repository"].find_all.return_value = []
    app.dependency_overrides[get_list_service] = lambda: real_list_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.get("/databases")

    mock_infra["repository"].find_all.assert_called_once()


# ---------------------------------------------------------------------------
# T073: Empty list case
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_returns_200_with_empty_list_when_no_databases(
    mock_infra, real_list_service
):
    """
    GET /databases → 200 with empty array and total=0 when no databases exist.
    """
    mock_infra["repository"].find_all.return_value = []
    app.dependency_overrides[get_list_service] = lambda: real_list_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/databases")

    assert response.status_code == 200
    data = response.json()
    assert data["databases"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_empty_list_still_calls_repository(mock_infra, real_list_service):
    """
    Verify the repository is always consulted, even when returning empty list.
    """
    mock_infra["repository"].find_all.return_value = []
    app.dependency_overrides[get_list_service] = lambda: real_list_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.get("/databases")

    mock_infra["repository"].find_all.assert_called_once()
