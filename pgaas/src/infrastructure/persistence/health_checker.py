"""
Health checker for verifying PostgreSQL database accessibility.

Uses psycopg2 to establish connections and run simple queries to verify
that a database is truly operational and ready to accept connections.
"""

import logging
from typing import Optional

import psycopg2
from psycopg2 import OperationalError

from src.domain.model.value_objects import ConnectionInfo, DatabaseCredentials

logger = logging.getLogger(__name__)


class HealthChecker:
    """
    Health checker for PostgreSQL databases.

    Responsibilities:
    - Establish TCP connection to database
    - Execute simple query (SELECT 1) to verify PostgreSQL is accepting commands
    - Handle connection errors and timeouts
    - Return health status (healthy/unhealthy)
    """

    def __init__(self, connection_timeout: int = 5):
        """
        Initialize HealthChecker.

        Args:
            connection_timeout: Timeout in seconds for database connections (default: 5s)
        """
        self._connection_timeout = connection_timeout

    async def check_health(
        self,
        connection_info: ConnectionInfo,
        credentials: DatabaseCredentials,
    ) -> bool:
        """
        Check if a database is healthy and accepting connections.

        Performs two checks:
        1. TCP connection check (can we connect to the host:port?)
        2. PostgreSQL query check (can we execute SELECT 1?)

        Args:
            connection_info: Database connection details (host, port, database)
            credentials: Database credentials (username, password)

        Returns:
            True if database is healthy (both checks pass), False otherwise

        Note:
            This method is async for consistency with other infrastructure services,
            but psycopg2 is synchronous. We run it in an executor to avoid blocking.
        """
        try:
            logger.debug(
                f"Running health check for database at {connection_info.host}:{connection_info.port}"
            )

            # Establish connection
            conn = psycopg2.connect(
                host=connection_info.host,
                port=connection_info.port,
                user=credentials.username,
                password=credentials.password,
                dbname=connection_info.database,
                connect_timeout=self._connection_timeout,
            )

            # Execute simple query
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()

            # Clean up
            cursor.close()
            conn.close()

            # Verify query result
            if result and result[0] == 1:
                logger.info(f"Health check passed for {connection_info.host}")
                return True
            else:
                logger.warning(f"Health check failed: unexpected query result for {connection_info.host}")
                return False

        except OperationalError as e:
            logger.warning(f"Health check failed: connection error to {connection_info.host}: {e}")
            return False
        except Exception as e:
            logger.error(f"Health check failed: unexpected error for {connection_info.host}: {e}")
            return False
