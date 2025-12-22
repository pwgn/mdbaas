"""
Base class for Domain Events.

Domain Events represent significant state changes within the bounded context.
They are immutable records of something that happened in the domain.
"""

from abc import ABC
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4


class DomainEvent(ABC):
    """
    Base class for all Domain Events.

    Domain Events signal that something significant happened within the domain.
    They are immutable, past-tense records of state changes that other parts
    of the system can react to.

    Key Characteristics:
    - Immutable (cannot change after creation)
    - Past-tense names (e.g., DatabaseInstanceProvisioned, not ProvisionDatabase)
    - Timestamped (records when the event occurred)
    - Contains relevant data about what happened
    - May be published to event bus for inter-aggregate communication

    Example Events:
        - DatabaseInstanceProvisioningStarted (when provisioning begins)
        - DatabaseInstanceProvisioned (when database becomes operational)
        - DatabaseInstanceProvisioningFailed (when provisioning fails)
        - DatabaseInstanceHealthStatusChanged (when health status changes)

    Usage:
        Events are typically:
        1. Created by aggregate roots when state changes
        2. Stored alongside aggregate state (event sourcing, optional)
        3. Published to event bus for other aggregates/services to react
        4. Used for audit logging and debugging
    """

    def __init__(
        self,
        event_id: UUID | None = None,
        occurred_at: datetime | None = None,
    ) -> None:
        """
        Initialize a Domain Event.

        Args:
            event_id: Unique identifier for this event. If None, generates new UUID.
            occurred_at: When the event occurred. If None, uses current UTC time.
        """
        self._event_id = event_id if event_id is not None else uuid4()
        self._occurred_at = (
            occurred_at if occurred_at is not None
            else datetime.now(timezone.utc)
        )

    @property
    def event_id(self) -> UUID:
        """Get the event's unique identifier (immutable)."""
        return self._event_id

    @property
    def occurred_at(self) -> datetime:
        """Get when the event occurred (immutable)."""
        return self._occurred_at

    @property
    def event_type(self) -> str:
        """
        Get the event type name (class name).

        Returns:
            The event class name (e.g., 'DatabaseInstanceProvisioned')
        """
        return self.__class__.__name__

    def to_dict(self) -> dict[str, Any]:
        """
        Serialize event to dictionary for storage or transmission.

        Returns:
            Dictionary representation of the event

        Note:
            Subclasses should override this to include their specific attributes.
        """
        return {
            "event_id": str(self.event_id),
            "event_type": self.event_type,
            "occurred_at": self.occurred_at.isoformat(),
        }

    def __eq__(self, other: object) -> bool:
        """
        Check equality based on event ID.

        Two events are equal if they have the same ID (same event occurrence).

        Args:
            other: Another object to compare

        Returns:
            True if both are domain events with the same ID
        """
        if not isinstance(other, DomainEvent):
            return False
        return self.event_id == other.event_id

    def __hash__(self) -> int:
        """
        Generate hash based on event ID.

        Allows events to be used in sets and as dictionary keys.
        """
        return hash(self.event_id)

    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"{self.event_type}("
            f"event_id={self.event_id}, "
            f"occurred_at={self.occurred_at.isoformat()})"
        )
