"""
Domain model tests for Value Objects.

These tests verify that Value Objects enforce validation rules and
implement value equality correctly. Written BEFORE implementation (TDD Red phase).
"""

import pytest
from datetime import datetime, timezone

# Import will fail initially - this is expected in TDD Red phase
from src.domain.model.value_objects import (
    DatabaseName,
    DatabaseState,
    DatabaseCredentials,
    ConnectionInfo,
    HealthStatus,
)


class TestDatabaseNameValueObject:
    """Tests for DatabaseName value object validation."""

    def test_create_valid_database_name(self):
        """
        Test creating DatabaseName with valid name.

        Validation: 3-63 chars, alphanumeric + hyphens + underscores.
        """
        valid_names = [
            "my-db",
            "test_database",
            "app-db-123",
            "user_service_db",
            "a1b",  # Minimum 3 chars
            "a" * 63,  # Maximum 63 chars
        ]

        for name_str in valid_names:
            name = DatabaseName(name_str)
            assert name.value == name_str

    def test_database_name_too_short_raises_error(self):
        """
        Test that DatabaseName with < 3 characters raises ValueError.

        Validation: Minimum length is 3 characters.
        """
        with pytest.raises(ValueError, match="must be between 3 and 63 characters"):
            DatabaseName("ab")

    def test_database_name_too_long_raises_error(self):
        """
        Test that DatabaseName with > 63 characters raises ValueError.

        Validation: Maximum length is 63 characters.
        """
        long_name = "a" * 64
        with pytest.raises(ValueError, match="must be between 3 and 63 characters"):
            DatabaseName(long_name)

    def test_database_name_invalid_characters_raises_error(self):
        """
        Test that DatabaseName with invalid characters raises ValueError.

        Validation: Only alphanumeric, hyphens, and underscores allowed.
        """
        invalid_names = [
            "my db",  # Space
            "my.db",  # Period
            "my@db",  # At sign
            "my!db",  # Exclamation
            "my#db",  # Hash
            "my$db",  # Dollar sign
        ]

        for invalid_name in invalid_names:
            with pytest.raises(ValueError, match="must contain only alphanumeric characters, hyphens, and underscores"):
                DatabaseName(invalid_name)

    def test_database_name_empty_string_raises_error(self):
        """
        Test that empty DatabaseName raises ValueError.

        Validation: Name cannot be empty.
        """
        with pytest.raises(ValueError, match="must be between 3 and 63 characters"):
            DatabaseName("")

    def test_database_name_value_equality(self):
        """
        Test that DatabaseName instances are equal if values match.

        Value Object principle: Equality based on value, not identity.
        """
        name1 = DatabaseName("my-db")
        name2 = DatabaseName("my-db")

        assert name1 == name2
        assert hash(name1) == hash(name2)

    def test_database_name_value_inequality(self):
        """
        Test that DatabaseName instances are not equal if values differ.

        Value Object principle: Different values means different objects.
        """
        name1 = DatabaseName("db1")
        name2 = DatabaseName("db2")

        assert name1 != name2


class TestDatabaseStateValueObject:
    """Tests for DatabaseState value object."""

    def test_create_valid_database_states(self):
        """
        Test creating all valid DatabaseState values.

        Valid states: PROVISIONING, RUNNING, ERROR, STOPPED.
        """
        provisioning = DatabaseState.PROVISIONING
        running = DatabaseState.RUNNING
        error = DatabaseState.ERROR
        stopped = DatabaseState.STOPPED

        assert provisioning.value == "provisioning"
        assert running.value == "running"
        assert error.value == "error"
        assert stopped.value == "stopped"

    def test_database_state_from_string(self):
        """
        Test creating DatabaseState from string value.

        Should accept valid state strings.
        """
        state = DatabaseState("running")
        assert state == DatabaseState.RUNNING

    def test_database_state_invalid_string_raises_error(self):
        """
        Test that invalid state string raises ValueError.

        Validation: Only predefined states are allowed.
        """
        with pytest.raises(ValueError):
            DatabaseState("invalid_state")

    def test_database_state_equality(self):
        """
        Test DatabaseState value equality.

        Value Object principle: Same state values are equal.
        """
        state1 = DatabaseState.RUNNING
        state2 = DatabaseState.RUNNING

        assert state1 == state2


class TestDatabaseCredentialsValueObject:
    """Tests for DatabaseCredentials value object."""

    def test_create_valid_credentials(self):
        """
        Test creating DatabaseCredentials with valid username and password.
        """
        credentials = DatabaseCredentials(
            username="user_abc123",
            password="SecurePassword123!SecurePassword123!"  # 32+ chars
        )

        assert credentials.username == "user_abc123"
        assert credentials.password == "SecurePassword123!SecurePassword123!"

    def test_credentials_username_cannot_be_empty(self):
        """
        Test that empty username raises ValueError.

        Validation: Username must not be empty.
        """
        with pytest.raises(ValueError, match="Username cannot be empty"):
            DatabaseCredentials(username="", password="Pass123!")

    def test_credentials_password_cannot_be_empty(self):
        """
        Test that empty password raises ValueError.

        Validation: Password must not be empty.
        """
        with pytest.raises(ValueError, match="Password cannot be empty"):
            DatabaseCredentials(username="user_test", password="")

    def test_credentials_password_minimum_length(self):
        """
        Test that password with < 32 characters raises ValueError.

        Validation: Password must be at least 32 characters for security.
        """
        short_password = "a" * 31
        with pytest.raises(ValueError, match="Password must be at least 32 characters"):
            DatabaseCredentials(username="user_test", password=short_password)

    def test_credentials_value_equality(self):
        """
        Test DatabaseCredentials value equality.

        Value Object principle: Same username+password means equal.
        """
        cred1 = DatabaseCredentials(
            username="user123",
            password="a" * 32
        )
        cred2 = DatabaseCredentials(
            username="user123",
            password="a" * 32
        )

        assert cred1 == cred2
        assert hash(cred1) == hash(cred2)

    def test_credentials_immutable(self):
        """
        Test that DatabaseCredentials attributes cannot be modified.

        Value Object principle: Value Objects are immutable.
        """
        credentials = DatabaseCredentials(
            username="user_test",
            password="a" * 32
        )

        # Attempting to modify should raise AttributeError (frozen dataclass)
        with pytest.raises(AttributeError):
            credentials.username = "new_user"


class TestConnectionInfoValueObject:
    """Tests for ConnectionInfo value object."""

    def test_create_valid_connection_info(self):
        """
        Test creating ConnectionInfo with valid parameters.
        """
        conn_info = ConnectionInfo(
            host="postgres-mydb.postgres.default.svc.cluster.local",
            port=5432,
            database="postgres"
        )

        assert conn_info.host == "postgres-mydb.postgres.default.svc.cluster.local"
        assert conn_info.port == 5432
        assert conn_info.database == "postgres"

    def test_connection_info_host_cannot_be_empty(self):
        """
        Test that empty host raises ValueError.

        Validation: Host must not be empty.
        """
        with pytest.raises(ValueError, match="Host cannot be empty"):
            ConnectionInfo(host="", port=5432, database="postgres")

    def test_connection_info_port_must_be_valid(self):
        """
        Test that invalid port raises ValueError.

        Validation: Port must be between 1 and 65535.
        """
        with pytest.raises(ValueError, match="Port must be between 1 and 65535"):
            ConnectionInfo(host="localhost", port=0, database="postgres")

        with pytest.raises(ValueError, match="Port must be between 1 and 65535"):
            ConnectionInfo(host="localhost", port=70000, database="postgres")

    def test_connection_info_database_cannot_be_empty(self):
        """
        Test that empty database name raises ValueError.

        Validation: Database name must not be empty.
        """
        with pytest.raises(ValueError, match="Database name cannot be empty"):
            ConnectionInfo(host="localhost", port=5432, database="")

    def test_connection_info_value_equality(self):
        """
        Test ConnectionInfo value equality.

        Value Object principle: Same host+port+database means equal.
        """
        conn1 = ConnectionInfo(host="localhost", port=5432, database="postgres")
        conn2 = ConnectionInfo(host="localhost", port=5432, database="postgres")

        assert conn1 == conn2
        assert hash(conn1) == hash(conn2)


class TestHealthStatusValueObject:
    """Tests for HealthStatus value object."""

    def test_create_healthy_status(self):
        """
        Test creating HealthStatus with is_healthy=True.
        """
        health = HealthStatus(is_healthy=True)

        assert health.is_healthy is True
        assert isinstance(health.checked_at, datetime)

    def test_create_unhealthy_status(self):
        """
        Test creating HealthStatus with is_healthy=False.
        """
        health = HealthStatus(is_healthy=False)

        assert health.is_healthy is False
        assert isinstance(health.checked_at, datetime)

    def test_health_status_timestamp_is_utc(self):
        """
        Test that HealthStatus timestamp is in UTC timezone.

        Validation: All timestamps must be timezone-aware UTC.
        """
        health = HealthStatus(is_healthy=True)

        assert health.checked_at.tzinfo == timezone.utc

    def test_health_status_with_custom_timestamp(self):
        """
        Test creating HealthStatus with custom timestamp.
        """
        custom_time = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        health = HealthStatus(is_healthy=True, checked_at=custom_time)

        assert health.checked_at == custom_time

    def test_health_status_value_equality(self):
        """
        Test HealthStatus value equality.

        Value Object principle: Same is_healthy+timestamp means equal.
        """
        timestamp = datetime.now(timezone.utc)
        health1 = HealthStatus(is_healthy=True, checked_at=timestamp)
        health2 = HealthStatus(is_healthy=True, checked_at=timestamp)

        assert health1 == health2
