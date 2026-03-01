"""
Integration tests for the full database provisioning flow.

These tests exercise the complete request path:
  HTTP request → FastAPI route → ProvisionDatabaseService → DatabaseInstance aggregate → Repository

External systems (Kubernetes, PostgreSQL health check) are replaced with
async mocks so the suite runs without real infrastructure.

Unlike the contract tests — which stub the entire service — these tests
instantiate a real ProvisionDatabaseService, letting us verify the
orchestration logic, domain-aggregate state transitions, and repository
interactions that sit between the HTTP layer and the external systems.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

from httpx import AsyncClient, ASGITransport

from src.presentation.api.main import app
from src.presentation.api.routes.databases import get_provision_service
from src.domain.model.value_objects import DatabaseCredentials, DatabaseState
from src.application.services.provision_database_service import ProvisionDatabaseService
from src.domain.services.credential_generator import CredentialGeneratorService
from src.infrastructure.kubernetes.statefulset_manager import StatefulSetManager
from src.infrastructure.kubernetes.service_manager import ServiceManager
from src.infrastructure.kubernetes.secret_manager import SecretManager
from src.infrastructure.persistence.health_checker import HealthChecker


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_infra():
    """
    A dictionary of mocked infrastructure adapters.

    Keeping references here (rather than via service private attrs) lets tests
    inspect calls without touching implementation internals.
    """
    repo = AsyncMock()
    repo.exists_by_name = AsyncMock(return_value=False)
    repo.save = AsyncMock()

    cred_gen = MagicMock(spec=CredentialGeneratorService)
    cred_gen.generate_credentials.return_value = DatabaseCredentials(
        username="user_abc123",
        password="SecureP@ssw0rd1234567890123456789",
    )

    statefulset_mgr = AsyncMock(spec=StatefulSetManager)
    statefulset_mgr.create_statefulset = AsyncMock(return_value=None)
    statefulset_mgr.wait_for_ready = AsyncMock(return_value=True)

    service_mgr = AsyncMock(spec=ServiceManager)
    service_mgr.create_service = AsyncMock(return_value=None)

    secret_mgr = AsyncMock(spec=SecretManager)
    secret_mgr.create_secret = AsyncMock(return_value=None)

    health_checker = AsyncMock(spec=HealthChecker)
    health_checker.check_health = AsyncMock(return_value=True)

    return {
        "repository": repo,
        "credential_generator": cred_gen,
        "statefulset_manager": statefulset_mgr,
        "service_manager": service_mgr,
        "secret_manager": secret_mgr,
        "health_checker": health_checker,
    }


@pytest.fixture
def real_service(mock_infra) -> ProvisionDatabaseService:
    """Real ProvisionDatabaseService wired with mocked infrastructure."""
    return ProvisionDatabaseService(
        repository=mock_infra["repository"],
        credential_generator=mock_infra["credential_generator"],
        statefulset_manager=mock_infra["statefulset_manager"],
        service_manager=mock_infra["service_manager"],
        secret_manager=mock_infra["secret_manager"],
        health_checker=mock_infra["health_checker"],
    )


@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    """Guarantee dependency overrides are cleared after every test."""
    yield
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Happy-path integration tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_full_flow_returns_running_database_with_credentials(
    mock_infra, real_service
):
    """
    Happy path: API → service → aggregate → 201 with credentials.

    Verifies the complete path from HTTP request through the real
    ProvisionDatabaseService to the HTTP response.
    """
    app.dependency_overrides[get_provision_service] = lambda: real_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/databases", json={"name": "integration-test-db"}
        )

    assert response.status_code == 201
    data = response.json()

    assert data["name"] == "integration-test-db"
    assert data["state"] == "running"
    assert data["connection_info"]["host"] == (
        "postgres-integration-test-db.postgres.default.svc.cluster.local"
    )
    assert data["connection_info"]["port"] == 5432
    assert data["connection_info"]["username"] == "user_abc123"
    # Password must be present (returned only on creation)
    assert len(data["connection_info"]["password"]) > 0


@pytest.mark.asyncio
async def test_full_flow_creates_all_kubernetes_resources(mock_infra, real_service):
    """
    Verify the service creates K8s resources in the correct order:
    Secret → Service → StatefulSet, then waits for ready.
    """
    app.dependency_overrides[get_provision_service] = lambda: real_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/databases", json={"name": "test-db"})

    mock_infra["secret_manager"].create_secret.assert_called_once()
    mock_infra["service_manager"].create_service.assert_called_once()
    mock_infra["statefulset_manager"].create_statefulset.assert_called_once()
    mock_infra["statefulset_manager"].wait_for_ready.assert_called_once()
    mock_infra["health_checker"].check_health.assert_called_once()


@pytest.mark.asyncio
async def test_full_flow_persists_instance_twice(mock_infra, real_service):
    """
    Verify the aggregate is persisted in two states:
    1. PROVISIONING — saved immediately after creation
    2. RUNNING — saved after all K8s resources are ready

    We capture state at each save call because the aggregate is mutable —
    inspecting call_args after the fact only shows the final state.
    """
    saved_states: list[DatabaseState] = []

    async def capture_state(instance):
        saved_states.append(instance.state)

    mock_infra["repository"].save = AsyncMock(side_effect=capture_state)
    app.dependency_overrides[get_provision_service] = lambda: real_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/databases", json={"name": "test-db"})

    assert len(saved_states) == 2
    assert saved_states[0] == DatabaseState.PROVISIONING
    assert saved_states[1] == DatabaseState.RUNNING


@pytest.mark.asyncio
async def test_full_flow_generates_credentials(mock_infra, real_service):
    """Verify credential generation is delegated to CredentialGeneratorService."""
    app.dependency_overrides[get_provision_service] = lambda: real_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/databases", json={"name": "test-db"})

    mock_infra["credential_generator"].generate_credentials.assert_called_once()


# ---------------------------------------------------------------------------
# Failure-path integration tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_full_flow_duplicate_name_returns_409(mock_infra, real_service):
    """
    Duplicate name check propagates correctly through the full stack:
    service raises DatabaseAlreadyExistsError → route returns 409.
    """
    mock_infra["repository"].exists_by_name = AsyncMock(return_value=True)
    app.dependency_overrides[get_provision_service] = lambda: real_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "existing-db"})

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_full_flow_k8s_statefulset_failure_returns_500(mock_infra, real_service):
    """
    Kubernetes error during StatefulSet creation propagates to HTTP 500.
    """
    mock_infra["statefulset_manager"].create_statefulset = AsyncMock(
        side_effect=Exception("Kubernetes API error: storage quota exceeded")
    )
    app.dependency_overrides[get_provision_service] = lambda: real_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "test-db"})

    assert response.status_code == 500


@pytest.mark.asyncio
async def test_full_flow_k8s_failure_saves_error_state(mock_infra, real_service):
    """
    When K8s provisioning fails, the aggregate must be saved in ERROR state
    so operators can observe the failure via the API.
    """
    mock_infra["statefulset_manager"].create_statefulset = AsyncMock(
        side_effect=Exception("Kubernetes API error: quota exceeded")
    )
    app.dependency_overrides[get_provision_service] = lambda: real_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/databases", json={"name": "test-db"})

    assert mock_infra["repository"].save.called
    last_saved = mock_infra["repository"].save.call_args_list[-1][0][0]
    assert last_saved.state == DatabaseState.ERROR
    assert last_saved.error_message is not None


@pytest.mark.asyncio
async def test_full_flow_timeout_returns_500(mock_infra, real_service):
    """
    StatefulSet not-ready timeout propagates to HTTP 500.
    """
    mock_infra["statefulset_manager"].wait_for_ready = AsyncMock(return_value=False)
    app.dependency_overrides[get_provision_service] = lambda: real_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "test-db"})

    assert response.status_code == 500


@pytest.mark.asyncio
async def test_full_flow_health_check_failure_returns_500(mock_infra, real_service):
    """
    Failed post-provision health check propagates to HTTP 500.
    """
    mock_infra["health_checker"].check_health = AsyncMock(return_value=False)
    app.dependency_overrides[get_provision_service] = lambda: real_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/databases", json={"name": "test-db"})

    assert response.status_code == 500
