"""
Repository interface for DatabaseInstance aggregate root.

This interface defines the persistence contract for DatabaseInstance aggregates.
Implementation lives in the infrastructure layer (dependency inversion).
"""

from abc import ABC, abstractmethod
from typing import List
from uuid import UUID

# Forward reference to avoid circular imports
# Actual DatabaseInstance import will be in implementation
# We'll use TYPE_CHECKING to import for type hints only
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain.model.database_instance import DatabaseInstance
    from src.domain.model.value_objects import DatabaseName


class IDatabaseInstanceRepository(ABC):
    """
    Repository interface for DatabaseInstance aggregate roots.

    This interface defines persistence operations for DatabaseInstance aggregates
    following the Repository pattern from Domain-Driven Design.

    Key Principles:
    - Interface defined in domain layer (no infrastructure dependencies)
    - Implementation provided by infrastructure layer (SQLAlchemy, etc.)
    - Only aggregate roots have repositories (not every entity/value object)
    - Repository methods use domain language, not database language
    - Returns domain objects (DatabaseInstance), not ORM models

    Implementation Note:
        The infrastructure layer will implement this interface using SQLAlchemy
        to persist DatabaseInstance aggregates to PostgreSQL. The domain layer
        has ZERO knowledge of how persistence works (persistence ignorance).
    """

    @abstractmethod
    async def find_by_id(self, id: UUID) -> "DatabaseInstance | None":
        """
        Retrieve a DatabaseInstance by its unique identifier.

        Args:
            id: Unique identifier of the DatabaseInstance

        Returns:
            The DatabaseInstance if found, None otherwise

        Example:
            instance = await repo.find_by_id(UUID("123e4567-e89b-12d3-a456-426614174000"))
            if instance:
                print(f"Found database: {instance.name}")
        """
        ...

    @abstractmethod
    async def find_by_name(self, name: "DatabaseName") -> "DatabaseInstance | None":
        """
        Retrieve a DatabaseInstance by its unique name.

        Args:
            name: DatabaseName value object

        Returns:
            The DatabaseInstance if found, None otherwise

        Example:
            name = DatabaseName("my-app-db")
            instance = await repo.find_by_name(name)
            if instance:
                print(f"Database state: {instance.state}")
        """
        ...

    @abstractmethod
    async def find_all(self) -> List["DatabaseInstance"]:
        """
        Retrieve all DatabaseInstances.

        Returns:
            List of all DatabaseInstance aggregates (empty list if none exist)

        Note:
            For production systems with many instances, consider adding
            pagination parameters (offset, limit) to this method.

        Example:
            instances = await repo.find_all()
            print(f"Total databases: {len(instances)}")
            for instance in instances:
                print(f"  - {instance.name}: {instance.state}")
        """
        ...

    @abstractmethod
    async def save(self, database_instance: "DatabaseInstance") -> None:
        """
        Persist a DatabaseInstance (create new or update existing).

        This method handles both creation of new instances and updates to
        existing instances. The repository determines whether to INSERT or
        UPDATE based on whether the aggregate already exists.

        Args:
            database_instance: The DatabaseInstance aggregate to persist

        Raises:
            May raise persistence-specific exceptions (e.g., unique constraint
            violation if name already exists). Application layer should handle.

        Example:
            # Create new instance
            instance = DatabaseInstance(name=DatabaseName("new-db"))
            await repo.save(instance)

            # Update existing instance
            instance.mark_as_running(connection_info)
            await repo.save(instance)
        """
        ...

    @abstractmethod
    async def exists_by_name(self, name: "DatabaseName") -> bool:
        """
        Check if a DatabaseInstance with the given name already exists.

        This method supports the name uniqueness invariant enforced by the
        DatabaseInstance aggregate. Used for duplicate detection before
        provisioning.

        Args:
            name: DatabaseName value object to check

        Returns:
            True if a DatabaseInstance with this name exists, False otherwise

        Example:
            name = DatabaseName("my-app-db")
            if await repo.exists_by_name(name):
                raise ValueError(f"Database {name} already exists")
        """
        ...
