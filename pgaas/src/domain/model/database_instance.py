"""
DatabaseInstance Aggregate Root.

The DatabaseInstance is the core aggregate in the Database Provisioning domain.
It encapsulates all business logic related to database instance lifecycle,
state transitions, and invariants.
"""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from src.domain.model.base import Entity
from src.domain.model.value_objects import (
    DatabaseName,
    DatabaseState,
    DatabaseCredentials,
    ConnectionInfo,
    HealthStatus,
)
from src.domain.events.database_events import (
    DatabaseInstanceProvisioningStarted,
    DatabaseInstanceProvisioned,
    DatabaseInstanceProvisioningFailed,
)
from src.domain.events.base import DomainEvent


class DatabaseInstance(Entity):
    """
    Aggregate root for Database Instance.

    Represents a PostgreSQL database instance in the platform. Enforces
    business rules and invariants for database provisioning, state transitions,
    and lifecycle management.

    Invariants:
    - Name must be unique across all database instances (enforced by repository)
    - State transitions must follow valid paths (PROVISIONING -> RUNNING or ERROR)
    - Credentials can only be set once during provisioning
    - Health status can only be updated for RUNNING instances
    - Cannot transition backwards (e.g., RUNNING -> PROVISIONING)

    Attributes:
        id: Unique identifier for the database instance
        name: Database name (unique, validated)
        state: Current state (PROVISIONING, RUNNING, ERROR, STOPPED)
        credentials: Database credentials (username/password, set once)
        connection_info: Connection details (host, port, database)
        health_status: Current health status (only for RUNNING instances)
        error_message: Error description (only for ERROR state)
        created_at: When the instance was created
        updated_at: When the instance was last modified
    """

    def __init__(
        self,
        name: DatabaseName,
        id: UUID | None = None,
        state: DatabaseState | None = None,
        credentials: DatabaseCredentials | None = None,
        connection_info: ConnectionInfo | None = None,
        health_status: HealthStatus | None = None,
        error_message: str | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        """
        Initialize a DatabaseInstance.

        For new instances (via factory method), only name should be provided.
        For reconstitution from persistence, all attributes can be provided.

        Args:
            name: Database name (required)
            id: Unique identifier (auto-generated if None)
            state: Current state (defaults to PROVISIONING for new instances)
            credentials: Database credentials (None initially)
            connection_info: Connection information (None initially)
            health_status: Health status (None initially)
            error_message: Error message (None initially)
            created_at: Creation timestamp (auto-generated if None)
            updated_at: Last update timestamp (auto-generated if None)
        """
        super().__init__(id=id)
        self._name = name
        self._state = state if state is not None else DatabaseState.PROVISIONING
        self._credentials = credentials
        self._connection_info = connection_info
        self._health_status = health_status
        self._error_message = error_message

        now = datetime.now(timezone.utc)
        self._created_at = created_at if created_at is not None else now
        self._updated_at = updated_at if updated_at is not None else now

        # Domain events list (cleared after publishing)
        self._domain_events: list[DomainEvent] = []

        # Publish provisioning started event for new instances
        if state is None:  # New instance being created
            self._add_domain_event(
                DatabaseInstanceProvisioningStarted(
                    database_id=self.id,
                    database_name=self.name.value,
                )
            )

    # Properties (getters)

    @property
    def name(self) -> DatabaseName:
        """Get the database name (immutable)."""
        return self._name

    @property
    def state(self) -> DatabaseState:
        """Get the current state."""
        return self._state

    @property
    def credentials(self) -> Optional[DatabaseCredentials]:
        """Get the database credentials (None if not yet provisioned)."""
        return self._credentials

    @property
    def connection_info(self) -> Optional[ConnectionInfo]:
        """Get the connection information (None if not yet provisioned)."""
        return self._connection_info

    @property
    def health_status(self) -> Optional[HealthStatus]:
        """Get the health status (None if not RUNNING)."""
        return self._health_status

    @property
    def error_message(self) -> Optional[str]:
        """Get the error message (None if not in ERROR state)."""
        return self._error_message

    @property
    def created_at(self) -> datetime:
        """Get the creation timestamp."""
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        """Get the last update timestamp."""
        return self._updated_at

    # Domain Event Management

    def get_domain_events(self) -> list[DomainEvent]:
        """
        Get all domain events raised by this aggregate.

        Returns:
            List of domain events (in order they were raised)
        """
        return self._domain_events.copy()

    def clear_domain_events(self) -> None:
        """
        Clear all domain events after they have been published.

        This should be called by the infrastructure layer after events
        have been published to the event bus.
        """
        self._domain_events.clear()

    def _add_domain_event(self, event: DomainEvent) -> None:
        """
        Add a domain event to the aggregate's event list.

        Args:
            event: Domain event to add
        """
        self._domain_events.append(event)

    # State Transition Methods

    def mark_as_running(
        self,
        connection_info: ConnectionInfo,
        credentials: DatabaseCredentials,
    ) -> None:
        """
        Transition the instance to RUNNING state.

        This should be called when the database has been successfully provisioned
        and is ready to accept connections.

        Invariants:
        - Can only transition from PROVISIONING to RUNNING
        - Credentials can only be set once
        - Connection info must be valid

        Args:
            connection_info: Connection details for the running database
            credentials: Database credentials

        Raises:
            ValueError: If state transition is invalid or credentials already set
        """
        # Enforce credentials immutability invariant FIRST
        # (so we get the right error message even if state is wrong)
        if self._credentials is not None:
            raise ValueError(
                "Credentials already set. Credentials are immutable once generated."
            )

        # Enforce state transition invariant
        if self._state != DatabaseState.PROVISIONING:
            raise ValueError(
                f"Invalid state transition: cannot transition from "
                f"{self._state.value} to RUNNING. Only PROVISIONING -> RUNNING is allowed."
            )

        # Update state
        self._state = DatabaseState.RUNNING
        self._connection_info = connection_info
        self._credentials = credentials
        self._updated_at = datetime.now(timezone.utc)

        # Publish event
        self._add_domain_event(
            DatabaseInstanceProvisioned(
                database_id=self.id,
                database_name=self.name.value,
                connection_host=connection_info.host,
                connection_port=connection_info.port,
            )
        )

    def mark_as_failed(self, error_message: str) -> None:
        """
        Transition the instance to ERROR state.

        This should be called when provisioning fails due to an error.

        Invariants:
        - Can transition from PROVISIONING or RUNNING to ERROR
        - Error message must be provided

        Args:
            error_message: Description of what went wrong

        Raises:
            ValueError: If error message is empty
        """
        if not error_message or not error_message.strip():
            raise ValueError("Error message cannot be empty")

        # Update state
        self._state = DatabaseState.ERROR
        self._error_message = error_message
        self._updated_at = datetime.now(timezone.utc)

        # Publish event
        self._add_domain_event(
            DatabaseInstanceProvisioningFailed(
                database_id=self.id,
                database_name=self.name.value,
                error_message=error_message,
            )
        )

    def update_health_status(self, health: HealthStatus) -> None:
        """
        Update the health status of a running database.

        Invariants:
        - Can only update health for RUNNING instances
        - Health status must be valid

        Args:
            health: New health status

        Raises:
            ValueError: If instance is not in RUNNING state
        """
        if self._state != DatabaseState.RUNNING:
            raise ValueError(
                f"can only update health status for RUNNING instances, "
                f"current state is {self._state.value}"
            )

        self._health_status = health
        self._updated_at = datetime.now(timezone.utc)

    def _transition_to_provisioning(self) -> None:
        """
        Attempted transition back to PROVISIONING state.

        This method exists to test invariant enforcement - it should always fail.
        Backwards state transitions are not allowed.

        Raises:
            ValueError: Always, as backwards transitions are invalid
        """
        raise ValueError(
            f"Invalid state transition: cannot transition from "
            f"{self._state.value} back to PROVISIONING"
        )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"DatabaseInstance("
            f"id={self.id}, "
            f"name={self.name.value!r}, "
            f"state={self.state.value})"
        )
