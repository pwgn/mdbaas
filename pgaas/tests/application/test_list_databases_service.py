"""
Tests for ListDatabasesService application service.

Tests the orchestration logic for listing all database instances.
"""

import pytest
from datetime import datetime, timezone
from uuid import uuid4
from unittest.mock import AsyncMock

from src.domain.model.database_instance import DatabaseInstance
from src.domain.model.value_objects import (
    DatabaseName,
    DatabaseState,
    DatabaseCredentials,
    ConnectionInfo,
)
from src.application.services.list_databases_service import ListDatabasesService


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


class TestListDatabasesService:
    """Test suite for ListDatabasesService."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        repo = AsyncMock()
        repo.find_all = AsyncMock(return_value=[])
        return repo

    @pytest.fixture
    def list_service(self, mock_repository):
        """Create ListDatabasesService with mocked dependencies."""
        return ListDatabasesService(repository=mock_repository)

    @pytest.mark.asyncio
    async def test_list_returns_empty_list_when_no_databases(
        self, list_service, mock_repository
    ):
        """Test that an empty list is returned when no databases exist."""
        mock_repository.find_all.return_value = []

        result = await list_service.list_all()

        assert result == []
        mock_repository.find_all.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_returns_all_instances(self, list_service, mock_repository):
        """Test that all database instances are returned."""
        instances = [
            make_running_instance("db-one"),
            make_running_instance("db-two"),
            make_running_instance("db-three"),
        ]
        mock_repository.find_all.return_value = instances

        result = await list_service.list_all()

        assert len(result) == 3
        names = {i.name.value for i in result}
        assert names == {"db-one", "db-two", "db-three"}

    @pytest.mark.asyncio
    async def test_list_returns_single_instance(self, list_service, mock_repository):
        """Test that a single instance is returned correctly."""
        instances = [make_running_instance("only-db")]
        mock_repository.find_all.return_value = instances

        result = await list_service.list_all()

        assert len(result) == 1
        assert result[0].name.value == "only-db"

    @pytest.mark.asyncio
    async def test_list_calls_find_all_on_repository(self, list_service, mock_repository):
        """Test that the service delegates to the repository's find_all method."""
        await list_service.list_all()

        mock_repository.find_all.assert_called_once_with()

    @pytest.mark.asyncio
    async def test_list_returns_instances_of_various_states(
        self, list_service, mock_repository
    ):
        """Test that instances in different states are all returned."""
        now = datetime.now(timezone.utc)
        running = make_running_instance("running-db")
        provisioning = DatabaseInstance(
            name=DatabaseName("provisioning-db"),
            id=uuid4(),
            state=DatabaseState.PROVISIONING,
            credentials=DatabaseCredentials(
                username="user_abc123",
                password="<hashed-not-returned-credentials-x>",
            ),
            created_at=now,
            updated_at=now,
        )
        mock_repository.find_all.return_value = [running, provisioning]

        result = await list_service.list_all()

        assert len(result) == 2
        states = {i.state for i in result}
        assert DatabaseState.RUNNING in states
        assert DatabaseState.PROVISIONING in states
