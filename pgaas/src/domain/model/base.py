"""
Base classes for Domain-Driven Design tactical patterns.

This module provides foundational classes for Entities and Value Objects,
implementing core DDD concepts with identity-based and value-based equality.
"""

from abc import ABC
from typing import Any
from uuid import UUID, uuid4


class Entity(ABC):
    """
    Base class for all Domain Entities.

    Entities are domain objects defined by their identity, not their attributes.
    Two entities with the same ID are considered equal, even if their other
    attributes differ.

    Key Characteristics:
    - Has a unique identifier (id)
    - Equality based on identity (id), not attributes
    - Mutable (attributes can change over time)
    - Has a lifecycle and history

    Example:
        A DatabaseInstance is an Entity because it has a unique ID and its
        state can change over time (Provisioning -> Running -> Error).
    """

    def __init__(self, id: UUID | None = None) -> None:
        """
        Initialize an Entity with a unique identifier.

        Args:
            id: Unique identifier for the entity. If None, generates a new UUID.
        """
        self._id = id if id is not None else uuid4()

    @property
    def id(self) -> UUID:
        """Get the entity's unique identifier (immutable)."""
        return self._id

    def __eq__(self, other: object) -> bool:
        """
        Check equality based on identity.

        Two entities are equal if they have the same ID, regardless of
        other attribute values.

        Args:
            other: Another object to compare

        Returns:
            True if both are instances of the same Entity class and have the same ID
        """
        if not isinstance(other, self.__class__):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        """
        Generate hash based on ID.

        Allows entities to be used in sets and as dictionary keys.
        Hash is based on ID only, consistent with __eq__.
        """
        return hash(self.id)

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"{self.__class__.__name__}(id={self.id})"


class ValueObject(ABC):
    """
    Base class for all Value Objects.

    Value Objects are domain objects defined by their attributes, not identity.
    Two value objects with the same attribute values are considered equal and
    interchangeable.

    Key Characteristics:
    - No unique identifier
    - Equality based on all attributes (value equality)
    - Immutable (cannot change after creation)
    - Interchangeable (two VOs with same values are equivalent)

    Example:
        A DatabaseName is a Value Object because "my-db" is "my-db" regardless
        of which DatabaseInstance it belongs to. DatabaseCredentials are Value
        Objects because username "user123" with password "pass456" is the same
        credentials anywhere.

    Implementation Note:
        Subclasses should use frozen dataclasses or properties without setters
        to enforce immutability.
    """

    def __eq__(self, other: object) -> bool:
        """
        Check equality based on all attributes.

        Two value objects are equal if they are instances of the same class
        and all their attributes have the same values.

        Args:
            other: Another object to compare

        Returns:
            True if both are instances of the same ValueObject class and
            have identical attribute values
        """
        if not isinstance(other, self.__class__):
            return False
        return self._get_equality_components() == other._get_equality_components()

    def __hash__(self) -> int:
        """
        Generate hash based on all attributes.

        Allows value objects to be used in sets and as dictionary keys.
        Hash is based on all attributes, consistent with __eq__.
        """
        return hash(self._get_equality_components())

    def _get_equality_components(self) -> tuple[Any, ...]:
        """
        Get components used for equality comparison.

        Subclasses must override this to return a tuple of all attributes
        that define the value object's value.

        Returns:
            Tuple of attribute values used for equality comparison

        Example:
            For DatabaseName:
                return (self.value,)

            For DatabaseCredentials:
                return (self.username, self.password)
        """
        # Default implementation: use all public attributes
        return tuple(
            v for k, v in sorted(self.__dict__.items())
            if not k.startswith('_')
        )

    def __repr__(self) -> str:
        """String representation for debugging."""
        attrs = ', '.join(
            f"{k}={v!r}"
            for k, v in sorted(self.__dict__.items())
            if not k.startswith('_')
        )
        return f"{self.__class__.__name__}({attrs})"
