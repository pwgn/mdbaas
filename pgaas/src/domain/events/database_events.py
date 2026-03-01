"""
Domain Events for Database Instance lifecycle.

These events signal significant state changes in the DatabaseInstance aggregate.
They enable event-driven architecture and audit trails.
"""

from datetime import datetime
from uuid import UUID

from src.domain.events.base import DomainEvent


class DatabaseInstanceProvisioningStarted(DomainEvent):
    """
    Event published when provisioning of a database instance begins.

    This event signals that a new database instance has been requested
    and the provisioning process has started.

    Attributes:
        database_id: Unique identifier of the database instance
        database_name: Name of the database being provisioned
    """

    def __init__(
        self,
        database_id: UUID,
        database_name: str,
        event_id: UUID | None = None,
        occurred_at: datetime | None = None,
    ) -> None:
        """
        Initialize DatabaseInstanceProvisioningStarted event.

        Args:
            database_id: Unique identifier of the database instance
            database_name: Name of the database being provisioned
            event_id: Unique identifier for this event (auto-generated if None)
            occurred_at: When the event occurred (auto-generated if None)
        """
        super().__init__(event_id=event_id, occurred_at=occurred_at)
        self._database_id = database_id
        self._database_name = database_name

    @property
    def database_id(self) -> UUID:
        """Get the database instance ID (immutable)."""
        return self._database_id

    @property
    def database_name(self) -> str:
        """Get the database name (immutable)."""
        return self._database_name

    def to_dict(self) -> dict:
        """Serialize event to dictionary."""
        base_dict = super().to_dict()
        base_dict.update({
            "database_id": str(self.database_id),
            "database_name": self.database_name,
        })
        return base_dict

    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"{self.event_type}("
            f"database_id={self.database_id}, "
            f"database_name={self.database_name}, "
            f"occurred_at={self.occurred_at.isoformat()})"
        )


class DatabaseInstanceProvisioned(DomainEvent):
    """
    Event published when a database instance has been successfully provisioned.

    This event signals that the database is now running and ready to accept
    connections. It includes connection information for clients.

    Attributes:
        database_id: Unique identifier of the database instance
        database_name: Name of the database
        connection_host: Hostname/FQDN for connecting to the database
        connection_port: Port for connecting to the database
    """

    def __init__(
        self,
        database_id: UUID,
        database_name: str,
        connection_host: str,
        connection_port: int,
        event_id: UUID | None = None,
        occurred_at: datetime | None = None,
    ) -> None:
        """
        Initialize DatabaseInstanceProvisioned event.

        Args:
            database_id: Unique identifier of the database instance
            database_name: Name of the database
            connection_host: Hostname/FQDN for connecting to the database
            connection_port: Port for connecting to the database
            event_id: Unique identifier for this event (auto-generated if None)
            occurred_at: When the event occurred (auto-generated if None)
        """
        super().__init__(event_id=event_id, occurred_at=occurred_at)
        self._database_id = database_id
        self._database_name = database_name
        self._connection_host = connection_host
        self._connection_port = connection_port

    @property
    def database_id(self) -> UUID:
        """Get the database instance ID (immutable)."""
        return self._database_id

    @property
    def database_name(self) -> str:
        """Get the database name (immutable)."""
        return self._database_name

    @property
    def connection_host(self) -> str:
        """Get the connection host (immutable)."""
        return self._connection_host

    @property
    def connection_port(self) -> int:
        """Get the connection port (immutable)."""
        return self._connection_port

    def to_dict(self) -> dict:
        """Serialize event to dictionary."""
        base_dict = super().to_dict()
        base_dict.update({
            "database_id": str(self.database_id),
            "database_name": self.database_name,
            "connection_host": self.connection_host,
            "connection_port": self.connection_port,
        })
        return base_dict

    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"{self.event_type}("
            f"database_id={self.database_id}, "
            f"database_name={self.database_name}, "
            f"connection={self.connection_host}:{self.connection_port}, "
            f"occurred_at={self.occurred_at.isoformat()})"
        )


class DatabaseInstanceHealthStatusChanged(DomainEvent):
    """
    Event published when the health status of a running database instance changes.

    Attributes:
        database_id: Unique identifier of the database instance
        database_name: Name of the database
        is_healthy: Whether the database is healthy
    """

    def __init__(
        self,
        database_id: UUID,
        database_name: str,
        is_healthy: bool,
        event_id: UUID | None = None,
        occurred_at: datetime | None = None,
    ) -> None:
        super().__init__(event_id=event_id, occurred_at=occurred_at)
        self._database_id = database_id
        self._database_name = database_name
        self._is_healthy = is_healthy

    @property
    def database_id(self) -> UUID:
        return self._database_id

    @property
    def database_name(self) -> str:
        return self._database_name

    @property
    def is_healthy(self) -> bool:
        return self._is_healthy

    def to_dict(self) -> dict:
        base_dict = super().to_dict()
        base_dict.update({
            "database_id": str(self.database_id),
            "database_name": self.database_name,
            "is_healthy": self.is_healthy,
        })
        return base_dict

    def __repr__(self) -> str:
        return (
            f"{self.event_type}("
            f"database_id={self.database_id}, "
            f"database_name={self.database_name}, "
            f"is_healthy={self.is_healthy}, "
            f"occurred_at={self.occurred_at.isoformat()})"
        )


class DatabaseInstanceProvisioningFailed(DomainEvent):
    """
    Event published when database instance provisioning fails.

    This event signals that an error occurred during provisioning and the
    database instance could not be created successfully.

    Attributes:
        database_id: Unique identifier of the database instance
        database_name: Name of the database that failed to provision
        error_message: Description of what went wrong
    """

    def __init__(
        self,
        database_id: UUID,
        database_name: str,
        error_message: str,
        event_id: UUID | None = None,
        occurred_at: datetime | None = None,
    ) -> None:
        """
        Initialize DatabaseInstanceProvisioningFailed event.

        Args:
            database_id: Unique identifier of the database instance
            database_name: Name of the database that failed to provision
            error_message: Description of what went wrong
            event_id: Unique identifier for this event (auto-generated if None)
            occurred_at: When the event occurred (auto-generated if None)
        """
        super().__init__(event_id=event_id, occurred_at=occurred_at)
        self._database_id = database_id
        self._database_name = database_name
        self._error_message = error_message

    @property
    def database_id(self) -> UUID:
        """Get the database instance ID (immutable)."""
        return self._database_id

    @property
    def database_name(self) -> str:
        """Get the database name (immutable)."""
        return self._database_name

    @property
    def error_message(self) -> str:
        """Get the error message (immutable)."""
        return self._error_message

    def to_dict(self) -> dict:
        """Serialize event to dictionary."""
        base_dict = super().to_dict()
        base_dict.update({
            "database_id": str(self.database_id),
            "database_name": self.database_name,
            "error_message": self.error_message,
        })
        return base_dict

    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"{self.event_type}("
            f"database_id={self.database_id}, "
            f"database_name={self.database_name}, "
            f"error_message={self.error_message!r}, "
            f"occurred_at={self.occurred_at.isoformat()})"
        )
