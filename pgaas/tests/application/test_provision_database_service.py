"""
Tests for ProvisionDatabaseService application service.

Tests the orchestration logic for provisioning new database instances,
including validation, duplicate detection, credential generation, K8s resource creation,
and state management.
"""

import pytest
from datetime import datetime, timezone
from uuid import uuid4, UUID
from unittest.mock import Mock, AsyncMock, patch

from src.domain.model.database_instance import DatabaseInstance
from src.domain.model.value_objects import (
    DatabaseName,
    DatabaseState,
    DatabaseCredentials,
    ConnectionInfo,
)
from src.domain.services.credential_generator import CredentialGeneratorService
from src.application.services.provision_database_service import (
    ProvisionDatabaseService,
    DatabaseAlreadyExistsError,
    ProvisioningFailedError,
)


class TestProvisionDatabaseService:
    """Test suite for ProvisionDatabaseService."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        repo = AsyncMock()
        repo.exists_by_name = AsyncMock(return_value=False)
        repo.save = AsyncMock()
        return repo

    @pytest.fixture
    def mock_credential_generator(self):
        """Create a mock credential generator."""
        generator = Mock(spec=CredentialGeneratorService)
        generator.generate_credentials.return_value = DatabaseCredentials(
            username="user_abc123",
            password="SecureP@ssw0rd1234567890123456789",
        )
        return generator

    @pytest.fixture
    def mock_statefulset_manager(self):
        """Create a mock StatefulSet manager."""
        manager = AsyncMock()
        manager.create_statefulset.return_value = None
        manager.wait_for_ready.return_value = True
        return manager

    @pytest.fixture
    def mock_service_manager(self):
        """Create a mock Service manager."""
        manager = AsyncMock()
        manager.create_service.return_value = None
        return manager

    @pytest.fixture
    def mock_secret_manager(self):
        """Create a mock Secret manager."""
        manager = AsyncMock()
        manager.create_secret.return_value = None
        return manager

    @pytest.fixture
    def mock_health_checker(self):
        """Create a mock health checker."""
        checker = AsyncMock()
        checker.check_health.return_value = True
        return checker

    @pytest.fixture
    def provision_service(
        self,
        mock_repository,
        mock_credential_generator,
        mock_statefulset_manager,
        mock_service_manager,
        mock_secret_manager,
        mock_health_checker,
    ):
        """Create ProvisionDatabaseService with mocked dependencies."""
        return ProvisionDatabaseService(
            repository=mock_repository,
            credential_generator=mock_credential_generator,
            statefulset_manager=mock_statefulset_manager,
            service_manager=mock_service_manager,
            secret_manager=mock_secret_manager,
            health_checker=mock_health_checker,
        )

    @pytest.mark.asyncio
    async def test_provision_new_database_successfully(
        self,
        provision_service,
        mock_repository,
        mock_credential_generator,
        mock_statefulset_manager,
        mock_service_manager,
        mock_secret_manager,
        mock_health_checker,
    ):
        """Test successful provisioning of a new database."""
        # Arrange
        db_name = "test-db"
        mock_repository.exists_by_name.return_value = False

        # Act
        result = await provision_service.provision(db_name)

        # Assert - Check name uniqueness was verified
        mock_repository.exists_by_name.assert_called_once_with(db_name)

        # Assert - Check credentials were generated
        mock_credential_generator.generate_credentials.assert_called_once()

        # Assert - Check K8s resources were created
        mock_secret_manager.create_secret.assert_called_once()
        mock_service_manager.create_service.assert_called_once()
        mock_statefulset_manager.create_statefulset.assert_called_once()

        # Assert - Check we waited for ready state
        mock_statefulset_manager.wait_for_ready.assert_called_once()

        # Assert - Check health was verified
        mock_health_checker.check_health.assert_called_once()

        # Assert - Check database was saved
        assert mock_repository.save.call_count == 2  # Once initially, once after provisioned

        # Assert - Verify returned instance
        assert isinstance(result, DatabaseInstance)
        assert result.name.value == db_name
        assert result.state == DatabaseState.RUNNING
        assert result.credentials is not None
        assert result.connection_info is not None

    @pytest.mark.asyncio
    async def test_provision_duplicate_database_raises_error(
        self,
        provision_service,
        mock_repository,
    ):
        """Test that provisioning a duplicate database name raises error."""
        # Arrange
        db_name = "existing-db"
        mock_repository.exists_by_name.return_value = True

        # Act & Assert
        with pytest.raises(DatabaseAlreadyExistsError) as exc_info:
            await provision_service.provision(db_name)

        assert db_name in str(exc_info.value)
        mock_repository.exists_by_name.assert_called_once_with(db_name)

    @pytest.mark.asyncio
    async def test_provision_invalid_database_name_raises_error(
        self,
        provision_service,
    ):
        """Test that invalid database names raise validation error."""
        # Arrange - name too short
        invalid_name = "ab"

        # Act & Assert
        with pytest.raises(ValueError) as exc_info:
            await provision_service.provision(invalid_name)

        assert "between 3 and 63 characters" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_provision_handles_kubernetes_api_error(
        self,
        provision_service,
        mock_repository,
        mock_statefulset_manager,
    ):
        """Test that Kubernetes API errors are handled properly."""
        # Arrange
        db_name = "test-db"
        mock_repository.exists_by_name.return_value = False
        mock_statefulset_manager.create_statefulset.side_effect = Exception(
            "Kubernetes API error: Insufficient resources"
        )

        # Act & Assert
        with pytest.raises(ProvisioningFailedError) as exc_info:
            await provision_service.provision(db_name)

        assert "Kubernetes API error" in str(exc_info.value)

        # Assert - Database should be saved in ERROR state
        assert mock_repository.save.called
        saved_instance = mock_repository.save.call_args[0][0]
        assert saved_instance.state == DatabaseState.ERROR
        assert saved_instance.error_message is not None

    @pytest.mark.asyncio
    async def test_provision_handles_timeout_waiting_for_ready(
        self,
        provision_service,
        mock_repository,
        mock_statefulset_manager,
    ):
        """Test that timeout waiting for ready state is handled."""
        # Arrange
        db_name = "test-db"
        mock_repository.exists_by_name.return_value = False
        mock_statefulset_manager.wait_for_ready.return_value = False  # Timeout

        # Act & Assert
        with pytest.raises(ProvisioningFailedError) as exc_info:
            await provision_service.provision(db_name)

        assert "timeout" in str(exc_info.value).lower()

        # Assert - Database should be marked as ERROR
        saved_instance = mock_repository.save.call_args[0][0]
        assert saved_instance.state == DatabaseState.ERROR

    @pytest.mark.asyncio
    async def test_provision_handles_health_check_failure(
        self,
        provision_service,
        mock_repository,
        mock_health_checker,
    ):
        """Test that health check failure is handled."""
        # Arrange
        db_name = "test-db"
        mock_repository.exists_by_name.return_value = False
        mock_health_checker.check_health.return_value = False  # Unhealthy

        # Act & Assert
        with pytest.raises(ProvisioningFailedError) as exc_info:
            await provision_service.provision(db_name)

        assert "health check failed" in str(exc_info.value).lower()

        # Assert - Database should be marked as ERROR
        saved_instance = mock_repository.save.call_args[0][0]
        assert saved_instance.state == DatabaseState.ERROR

    @pytest.mark.asyncio
    async def test_provision_creates_correct_connection_info(
        self,
        provision_service,
        mock_repository,
    ):
        """Test that connection info is generated correctly."""
        # Arrange
        db_name = "my-app-db"
        mock_repository.exists_by_name.return_value = False

        # Act
        result = await provision_service.provision(db_name)

        # Assert
        assert result.connection_info is not None
        assert result.connection_info.host == f"postgres-{db_name}.postgres.default.svc.cluster.local"
        assert result.connection_info.port == 5432
        assert result.connection_info.database == "postgres"

    @pytest.mark.asyncio
    async def test_provision_domain_events_are_published(
        self,
        provision_service,
        mock_repository,
    ):
        """Test that domain events are raised during provisioning."""
        # Arrange
        db_name = "test-db"
        mock_repository.exists_by_name.return_value = False

        # Act
        result = await provision_service.provision(db_name)

        # Assert
        events = result.get_domain_events()
        assert len(events) == 2  # ProvisioningStarted + Provisioned

        # Check first event is ProvisioningStarted
        assert events[0].__class__.__name__ == "DatabaseInstanceProvisioningStarted"
        assert events[0].database_name == db_name

        # Check second event is Provisioned
        assert events[1].__class__.__name__ == "DatabaseInstanceProvisioned"
        assert events[1].database_name == db_name
