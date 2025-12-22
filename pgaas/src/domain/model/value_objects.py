"""
Domain Value Objects for Database Provisioning context.

Value Objects are immutable domain objects defined by their attributes,
not by identity. They enforce validation rules and provide type safety.
"""

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from src.domain.model.base import ValueObject


class DatabaseName(ValueObject):
    """
    Value Object representing a validated database name.

    Validation Rules:
    - Length: 3-63 characters
    - Characters: Alphanumeric (a-z, A-Z, 0-9), hyphens (-), underscores (_)
    - Must be unique across all database instances (enforced by aggregate)

    Examples:
        >>> name = DatabaseName("my-app-db")
        >>> name.value
        'my-app-db'
    """

    def __init__(self, value: str) -> None:
        """
        Create a DatabaseName with validation.

        Args:
            value: The database name string

        Raises:
            ValueError: If name doesn't meet validation rules
        """
        # Validate length
        if not (3 <= len(value) <= 63):
            raise ValueError(
                f"Database name must be between 3 and 63 characters, got {len(value)}"
            )

        # Validate characters
        if not re.match(r'^[a-zA-Z0-9_-]+$', value):
            raise ValueError(
                "Database name must contain only alphanumeric characters, hyphens, and underscores"
            )

        self.value = value

    def _get_equality_components(self) -> tuple[Any, ...]:
        """Return components for equality comparison."""
        return (self.value,)

    def __str__(self) -> str:
        """String representation."""
        return self.value


class DatabaseState(str, Enum):
    """
    Enumeration of database lifecycle states.

    Valid States:
    - PROVISIONING: Database is being created and initialized
    - RUNNING: Database is operational and healthy
    - ERROR: Database encountered a failure
    - STOPPED: Database is intentionally stopped (future feature)

    State Transitions:
    - PROVISIONING → RUNNING (successful provisioning)
    - PROVISIONING → ERROR (provisioning failure)
    - RUNNING → ERROR (runtime failure)
    """

    PROVISIONING = "provisioning"
    RUNNING = "running"
    ERROR = "error"
    STOPPED = "stopped"

    def __str__(self) -> str:
        """String representation."""
        return self.value


@dataclass(frozen=True)
class DatabaseCredentials(ValueObject):
    """
    Value Object representing database authentication credentials.

    Characteristics:
    - Immutable (frozen dataclass)
    - Generated once during provisioning
    - Password must be minimum 32 characters for security

    Security:
    - Password stored hashed in persistence layer
    - Only returned to user once upon creation
    - Never logged in plaintext

    Examples:
        >>> creds = DatabaseCredentials(
        ...     username="user_abc123",
        ...     password="SecureP@ssw0rd1234567890123456789"
        ... )
    """

    username: str
    password: str

    def __post_init__(self) -> None:
        """
        Validate credentials after initialization.

        Raises:
            ValueError: If username or password invalid
        """
        if not self.username or len(self.username) == 0:
            raise ValueError("Username cannot be empty")

        if not self.password or len(self.password) == 0:
            raise ValueError("Password cannot be empty")

        if len(self.password) < 32:
            raise ValueError(
                f"Password must be at least 32 characters, got {len(self.password)}"
            )

    def _get_equality_components(self) -> tuple[Any, ...]:
        """Return components for equality comparison."""
        return (self.username, self.password)


@dataclass(frozen=True)
class ConnectionInfo(ValueObject):
    """
    Value Object representing database connection information.

    Contains network details required to connect to a database instance.

    Attributes:
        host: Kubernetes Service DNS name
        port: PostgreSQL port (1-65535)
        database: Database name (default: 'postgres')

    Examples:
        >>> conn = ConnectionInfo(
        ...     host="postgres-mydb.postgres.default.svc.cluster.local",
        ...     port=5432,
        ...     database="postgres"
        ... )
    """

    host: str
    port: int
    database: str

    def __post_init__(self) -> None:
        """
        Validate connection info after initialization.

        Raises:
            ValueError: If host, port, or database invalid
        """
        if not self.host or len(self.host) == 0:
            raise ValueError("Host cannot be empty")

        if not (1 <= self.port <= 65535):
            raise ValueError(
                f"Port must be between 1 and 65535, got {self.port}"
            )

        if not self.database or len(self.database) == 0:
            raise ValueError("Database name cannot be empty")

    def _get_equality_components(self) -> tuple[Any, ...]:
        """Return components for equality comparison."""
        return (self.host, self.port, self.database)


@dataclass(frozen=True)
class HealthStatus(ValueObject):
    """
    Value Object representing database health check status.

    Tracks the result of connectivity and operational health checks.

    Attributes:
        is_healthy: True if database is accessible and responding
        checked_at: When the health check was performed (UTC)

    Examples:
        >>> health = HealthStatus(is_healthy=True)
        >>> health.is_healthy
        True
        >>> health.checked_at  # Auto-generated UTC timestamp
    """

    is_healthy: bool
    checked_at: datetime = None

    def __post_init__(self) -> None:
        """
        Set default timestamp if not provided.

        Ensures checked_at is always a timezone-aware UTC datetime.
        """
        # Handle default timestamp (can't use mutable default in dataclass)
        if self.checked_at is None:
            object.__setattr__(
                self,
                'checked_at',
                datetime.now(timezone.utc)
            )

        # Ensure timestamp is timezone-aware UTC
        if self.checked_at.tzinfo is None:
            raise ValueError("checked_at must be timezone-aware")

    def _get_equality_components(self) -> tuple[Any, ...]:
        """Return components for equality comparison."""
        return (self.is_healthy, self.checked_at)
