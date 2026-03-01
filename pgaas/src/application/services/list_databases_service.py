"""
Application service for listing all database instances.

This service retrieves all provisioned database instances from the repository.
"""

import logging
from typing import TYPE_CHECKING

from src.domain.model.database_instance import DatabaseInstance

if TYPE_CHECKING:
    from src.domain.repositories.database_instance_repository import IDatabaseInstanceRepository

logger = logging.getLogger(__name__)


class ListDatabasesService:
    """
    Application service for listing all database instances.

    Responsibilities:
    - Query the repository for all database instances
    - Return the list to the caller
    """

    def __init__(self, repository: "IDatabaseInstanceRepository"):
        self._repository = repository

    async def list_all(self) -> list[DatabaseInstance]:
        """
        List all database instances.

        Returns:
            List of all DatabaseInstance aggregates (may be empty)
        """
        logger.info("Listing all database instances", extra={"operation": "list_all"})
        instances = await self._repository.find_all()
        logger.info(
            "List query complete",
            extra={"operation": "list_all", "count": len(instances)},
        )
        return instances
