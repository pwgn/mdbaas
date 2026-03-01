"""
Tests for GetDatabaseStatusService application service.

Tests the orchestration logic for querying database status,
including health checks, not-found handling, and state reporting.
"""

import pytest
from datetime import datetime, timezone
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

from src.domain.model.database_instance import DatabaseInstance
from src.domain.model.value_objects import (
    DatabaseName,
    DatabaseState,
    DatabaseCredentials,
    ConnectionInfo,
    HealthStatus,
)
from src.application.services.get_database_status_service import (
    GetDatabaseStatusService,
    DatabaseNotFoundError,
)


def make_running_instance(name: str = "test-db") -> DatabaseInstance:
    """Build a RUNNING DatabaseInstance for tests (bypass state-transition invariants)."""
    now = datetime.now(timezone.utc)
    instance = DatabaseInstance(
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
    return instance


class TestGetDatabaseStatusService:
    """Test suite for GetDatabaseStatusService."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        repo = AsyncMock()
        repo.find_by_name = AsyncMock(return_value=None)
        repo.save = AsyncMock()
        return repo

    @pytest.fixture
    def mock_health_checker(self):
        """Create a mock health checker."""
        checker = AsyncMock()
        checker.check_health = AsyncMock(return_value=True)
        return checker

    @pytest.fixture
    def status_service(self, mock_repository, mock_health_checker):
        """Create GetDatabaseStatusService with mocked dependencies."""
        return GetDatabaseStatusService(
            repository=mock_repository,
            health_checker=mock_health_checker,
        )

    @pytest.mark.asyncio
    async def test_get_status_returns_running_instance(
        self, status_service, mock_repository, mock_health_checker
    ):
        """Test successful status query for a running database."""
        # Arrange
        instance = make_running_instance("my-app-db")
        mock_repository.find_by_name.return_value = instance
        mock_health_checker.check_health.return_value = True

        # Act
        result = await status_service.get_status("my-app-db")

        # Assert
        assert result is not None
        assert result.name.value == "my-app-db"
        assert result.state == DatabaseState.RUNNING
        mock_repository.find_by_name.assert_called_once_with("my-app-db")

    @pytest.mark.asyncio
    async def test_get_status_raises_not_found_for_unknown_name(
        self, status_service, mock_repository
    ):
        """Test that querying a non-existent database raises DatabaseNotFoundError."""
        # Arrange
        mock_repository.find_by_name.return_value = None

        # Act & Assert
        with pytest.raises(DatabaseNotFoundError) as exc_info:
            await status_service.get_status("nonexistent-db")

        assert "nonexistent-db" in str(exc_info.value)
        mock_repository.find_by_name.assert_called_once_with("nonexistent-db")

    @pytest.mark.asyncio
    async def test_get_status_updates_health_for_running_instance(
        self, status_service, mock_repository, mock_health_checker
    ):
        """Test that a health check is performed and health status is updated."""
        # Arrange
        instance = make_running_instance("test-db")
        mock_repository.find_by_name.return_value = instance
        mock_health_checker.check_health.return_value = True

        # Act
        result = await status_service.get_status("test-db")

        # Assert - Health check was performed
        mock_health_checker.check_health.assert_called_once()

        # Assert - Health status was set on the aggregate
        assert result.health_status is not None
        assert result.health_status.is_healthy is True

    @pytest.mark.asyncio
    async def test_get_status_persists_updated_health_status(
        self, status_service, mock_repository, mock_health_checker
    ):
        """Test that the updated health status is saved to the repository."""
        # Arrange
        instance = make_running_instance("test-db")
        mock_repository.find_by_name.return_value = instance
        mock_health_checker.check_health.return_value = True

        # Act
        await status_service.get_status("test-db")

        # Assert - Repository save was called with the updated instance
        mock_repository.save.assert_called_once()
        saved_instance = mock_repository.save.call_args[0][0]
        assert saved_instance.health_status is not None

    @pytest.mark.asyncio
    async def test_get_status_records_unhealthy_status(
        self, status_service, mock_repository, mock_health_checker
    ):
        """Test that a failing health check is recorded correctly."""
        # Arrange
        instance = make_running_instance("test-db")
        mock_repository.find_by_name.return_value = instance
        mock_health_checker.check_health.return_value = False

        # Act
        result = await status_service.get_status("test-db")

        # Assert
        assert result.health_status is not None
        assert result.health_status.is_healthy is False

    @pytest.mark.asyncio
    async def test_get_status_does_not_run_health_check_for_non_running_instance(
        self, status_service, mock_repository, mock_health_checker
    ):
        """Test that health checks are skipped for non-RUNNING instances."""
        # Arrange - instance in PROVISIONING state
        now = datetime.now(timezone.utc)
        instance = DatabaseInstance(
            name=DatabaseName("test-db"),
            id=uuid4(),
            state=DatabaseState.PROVISIONING,
            credentials=DatabaseCredentials(
                username="user_abc123",
                password="<hashed-not-returned-credentials-x>",
            ),
            connection_info=None,
            created_at=now,
            updated_at=now,
        )
        mock_repository.find_by_name.return_value = instance

        # Act
        result = await status_service.get_status("test-db")

        # Assert - Health check should NOT be called for non-RUNNING instance
        mock_health_checker.check_health.assert_not_called()
        assert result.state == DatabaseState.PROVISIONING

    @pytest.mark.asyncio
    async def test_get_status_handles_health_check_exception_gracefully(
        self, status_service, mock_repository, mock_health_checker
    ):
        """Test that health check errors are handled gracefully (treated as unhealthy)."""
        # Arrange
        instance = make_running_instance("test-db")
        mock_repository.find_by_name.return_value = instance
        mock_health_checker.check_health.side_effect = Exception("Connection refused")

        # Act - Should not raise, health check error should be treated as unhealthy
        result = await status_service.get_status("test-db")

        # Assert
        assert result.health_status is not None
        assert result.health_status.is_healthy is False
