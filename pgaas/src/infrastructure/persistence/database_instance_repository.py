"""
DatabaseInstanceRepository implementation.

This is the infrastructure layer implementation of the IDatabaseInstanceRepository
interface defined in the domain layer. It maps between domain models (DatabaseInstance)
and ORM models (DatabaseInstanceORM), maintaining separation of concerns.
"""

from typing import Optional
from uuid import UUID
import bcrypt

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.model.database_instance import DatabaseInstance
from src.domain.model.value_objects import (
    DatabaseName,
    DatabaseState,
    DatabaseCredentials,
    ConnectionInfo,
    HealthStatus,
)
from src.domain.repositories.database_instance_repository import IDatabaseInstanceRepository
from src.infrastructure.persistence.models import DatabaseInstanceORM, DatabaseStateEnum


class DatabaseInstanceRepository(IDatabaseInstanceRepository):
    """
    SQLAlchemy implementation of IDatabaseInstanceRepository.

    This repository:
    - Maps domain DatabaseInstance ↔ ORM DatabaseInstanceORM
    - Handles password hashing/verification with bcrypt
    - Maintains domain model purity (domain has no SQLAlchemy knowledge)
    - Implements all repository interface methods
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize repository with database session.

        Args:
            session: SQLAlchemy async session for database operations
        """
        self._session = session

    async def find_by_id(self, instance_id: UUID) -> Optional[DatabaseInstance]:
        """
        Find a database instance by its unique ID.

        Args:
            instance_id: UUID of the database instance

        Returns:
            DatabaseInstance if found, None otherwise
        """
        result = await self._session.execute(
            select(DatabaseInstanceORM).where(DatabaseInstanceORM.id == instance_id)
        )
        orm_instance = result.scalar_one_or_none()

        if orm_instance is None:
            return None

        return self._to_domain(orm_instance)

    async def find_by_name(self, name: str) -> Optional[DatabaseInstance]:
        """
        Find a database instance by its unique name.

        Args:
            name: Database name string

        Returns:
            DatabaseInstance if found, None otherwise
        """
        result = await self._session.execute(
            select(DatabaseInstanceORM).where(DatabaseInstanceORM.name == name)
        )
        orm_instance = result.scalar_one_or_none()

        if orm_instance is None:
            return None

        return self._to_domain(orm_instance)

    async def find_all(self) -> list[DatabaseInstance]:
        """
        Retrieve all database instances.

        Returns:
            List of all DatabaseInstance aggregates
        """
        result = await self._session.execute(
            select(DatabaseInstanceORM).order_by(DatabaseInstanceORM.created_at.desc())
        )
        orm_instances = result.scalars().all()

        return [self._to_domain(orm) for orm in orm_instances]

    async def save(self, instance: DatabaseInstance) -> None:
        """
        Save a database instance (create or update).

        Args:
            instance: DatabaseInstance aggregate to persist

        Note:
            This method handles both insert (new) and update (existing) operations.
            SQLAlchemy's merge operation determines the correct action.
        """
        orm_instance = await self._to_orm(instance)

        # Merge handles both insert and update
        self._session.add(orm_instance)
        await self._session.flush()

    async def exists_by_name(self, name: str) -> bool:
        """
        Check if a database instance with the given name exists.

        Args:
            name: Database name string

        Returns:
            True if exists, False otherwise
        """
        result = await self._session.execute(
            select(DatabaseInstanceORM.id).where(DatabaseInstanceORM.name == name)
        )
        return result.scalar_one_or_none() is not None

    def _to_domain(self, orm: DatabaseInstanceORM) -> DatabaseInstance:
        """
        Map ORM model to domain aggregate.

        Args:
            orm: DatabaseInstanceORM instance

        Returns:
            DatabaseInstance aggregate

        Note:
            Password hash is stored in ORM but domain only needs to know
            credentials exist (password is only returned on initial creation).
        """
        # Map state enum
        state = DatabaseState(orm.state.value)

        # Map credentials (password is hashed in DB, we use a placeholder)
        # Placeholder must pass the 32-char minimum on DatabaseCredentials
        credentials = DatabaseCredentials(
            username=orm.username,
            password="<hashed-not-returned-credentials-x>",  # Password is hashed, not returned
        )

        # Map connection info
        connection_info = ConnectionInfo(
            host=orm.connection_host,
            port=orm.connection_port,
            database="postgres",  # Default database
        )

        # Map health status (if available)
        health_status = None
        if orm.last_health_check is not None and orm.health_status is not None:
            health_status = HealthStatus(
                is_healthy=orm.health_status,
                checked_at=orm.last_health_check,
            )

        # Reconstruct domain aggregate
        # We use the aggregate's internal method to reconstruct from persistence
        instance = DatabaseInstance(
            name=DatabaseName(orm.name),
            credentials=credentials,
        )

        # Restore persisted state (bypassing invariants for reconstruction)
        instance._id = orm.id
        instance._state = state
        instance._created_at = orm.created_at
        instance._updated_at = orm.updated_at
        instance._connection_info = connection_info if state != DatabaseState.PROVISIONING else None
        instance._health_status = health_status
        instance._error_message = orm.error_message
        instance._domain_events = []  # Events not persisted, only in-memory

        return instance

    async def _to_orm(self, instance: DatabaseInstance) -> DatabaseInstanceORM:
        """
        Map domain aggregate to ORM model.

        Args:
            instance: DatabaseInstance aggregate

        Returns:
            DatabaseInstanceORM instance

        Note:
            This method hashes passwords before persistence.
            If the instance already exists in DB, it fetches and updates it.
        """
        # Check if instance already exists (for updates)
        result = await self._session.execute(
            select(DatabaseInstanceORM).where(DatabaseInstanceORM.id == instance.id)
        )
        orm_instance = result.scalar_one_or_none()

        if orm_instance is None:
            # Create new ORM instance
            orm_instance = DatabaseInstanceORM(
                id=instance.id,
                name=instance.name.value,
                state=self._map_state_to_enum(instance.state),
                created_at=instance.created_at,
                updated_at=instance.updated_at,
                connection_host=instance.connection_info.host if instance.connection_info else "",
                connection_port=instance.connection_info.port if instance.connection_info else 5432,
                username=instance.credentials.username if instance.credentials else "",
                password_hash=self._hash_password(instance.credentials.password) if instance.credentials else "",
                last_health_check=instance.health_status.checked_at if instance.health_status else None,
                health_status=instance.health_status.is_healthy if instance.health_status else None,
                error_message=instance.error_message,
            )
        else:
            # Update existing ORM instance
            orm_instance.state = self._map_state_to_enum(instance.state)
            orm_instance.updated_at = instance.updated_at

            if instance.connection_info:
                orm_instance.connection_host = instance.connection_info.host
                orm_instance.connection_port = instance.connection_info.port

            if instance.health_status:
                orm_instance.last_health_check = instance.health_status.checked_at
                orm_instance.health_status = instance.health_status.is_healthy

            orm_instance.error_message = instance.error_message

            # Only update password if credentials exist and it's not the placeholder
            if instance.credentials and not instance.credentials.password.startswith("<hashed"):
                orm_instance.username = instance.credentials.username
                orm_instance.password_hash = self._hash_password(instance.credentials.password)

        return orm_instance

    def _map_state_to_enum(self, state: DatabaseState) -> DatabaseStateEnum:
        """Map domain DatabaseState to ORM DatabaseStateEnum."""
        state_mapping = {
            DatabaseState.PROVISIONING: DatabaseStateEnum.PROVISIONING,
            DatabaseState.RUNNING: DatabaseStateEnum.RUNNING,
            DatabaseState.ERROR: DatabaseStateEnum.ERROR,
            DatabaseState.STOPPED: DatabaseStateEnum.STOPPED,
        }
        return state_mapping[state]

    def _hash_password(self, password: str) -> str:
        """
        Hash password using bcrypt.

        Args:
            password: Plaintext password

        Returns:
            Bcrypt hash as string
        """
        # Skip hashing if it's the placeholder (used when loading from DB)
        if password.startswith("<hashed"):
            return password

        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")
