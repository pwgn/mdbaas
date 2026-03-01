"""
Application service for querying database instance status.

This service retrieves the current state and health of a provisioned
database instance by checking the repository and running a health check.
"""

import logging
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from src.domain.model.database_instance import DatabaseInstance
from src.domain.model.value_objects import DatabaseState, HealthStatus

if TYPE_CHECKING:
    from src.domain.repositories.database_instance_repository import IDatabaseInstanceRepository
    from src.infrastructure.persistence.health_checker import HealthChecker

logger = logging.getLogger(__name__)


class DatabaseNotFoundError(Exception):
    """Raised when querying a database instance that does not exist."""

    def __init__(self, database_name: str):
        self.database_name = database_name
        super().__init__(f"Database '{database_name}' does not exist")


class GetDatabaseStatusService:
    """
    Application service for querying the status of a database instance.

    Responsibilities:
    - Find the database instance by name
    - Run a health check if the instance is RUNNING
    - Update health status on the aggregate
    - Persist the updated aggregate
    - Return the database instance with current status
    """

    def __init__(
        self,
        repository: "IDatabaseInstanceRepository",
        health_checker: "HealthChecker",
    ):
        self._repository = repository
        self._health_checker = health_checker

    async def get_status(self, database_name: str) -> DatabaseInstance:
        """
        Get the current status of a database instance.

        Workflow:
        1. Look up the instance by name in the repository
        2. If not found, raise DatabaseNotFoundError
        3. If RUNNING, run health check and update health status
        4. Persist the updated aggregate
        5. Return the instance

        Args:
            database_name: Name of the database to query

        Returns:
            DatabaseInstance: The database instance with current status

        Raises:
            DatabaseNotFoundError: If no database with this name exists
        """
        ctx = {"database_name": database_name, "operation": "get_status"}
        logger.info("Status query started", extra=ctx)

        instance = await self._repository.find_by_name(database_name)
        if instance is None:
            logger.warning(
                "Status query: database not found",
                extra={**ctx, "reason": "not_found"},
            )
            raise DatabaseNotFoundError(database_name)

        logger.info(
            "Database instance found",
            extra={**ctx, "instance_id": str(instance.id), "state": instance.state.value},
        )

        # Only run health check for RUNNING instances
        if instance.state == DatabaseState.RUNNING:
            try:
                is_healthy = await self._health_checker.check_health(
                    connection_info=instance.connection_info,
                    credentials=instance.credentials,
                )
                health = HealthStatus(
                    is_healthy=is_healthy,
                    checked_at=datetime.now(timezone.utc),
                )
                instance.update_health_status(health)
                logger.info(
                    "Health check completed",
                    extra={**ctx, "is_healthy": is_healthy},
                )
            except Exception as e:
                # Treat health check errors as unhealthy — don't fail the status query
                logger.warning(
                    "Health check error (treating as unhealthy)",
                    extra={**ctx, "error": str(e)},
                )
                health = HealthStatus(
                    is_healthy=False,
                    checked_at=datetime.now(timezone.utc),
                )
                instance.update_health_status(health)

            await self._repository.save(instance)

        logger.info("Status query complete", extra=ctx)
        return instance
