"""
Application service for provisioning new database instances.

This service orchestrates the database provisioning workflow by coordinating
domain objects, infrastructure services, and business rules.
"""

import logging
from typing import TYPE_CHECKING

from src.domain.model.database_instance import DatabaseInstance
from src.domain.model.value_objects import (
    DatabaseName,
    DatabaseState,
    DatabaseCredentials,
    ConnectionInfo,
)
from src.domain.services.credential_generator import CredentialGeneratorService
from src.config.settings import settings

if TYPE_CHECKING:
    from src.domain.repositories.database_instance_repository import IDatabaseInstanceRepository
    from src.infrastructure.kubernetes.statefulset_manager import StatefulSetManager
    from src.infrastructure.kubernetes.service_manager import ServiceManager
    from src.infrastructure.kubernetes.secret_manager import SecretManager
    from src.infrastructure.persistence.health_checker import HealthChecker

logger = logging.getLogger(__name__)


class DatabaseAlreadyExistsError(Exception):
    """Raised when attempting to provision a database that already exists."""

    def __init__(self, database_name: str):
        self.database_name = database_name
        super().__init__(f"Database with name '{database_name}' already exists")


class ProvisioningFailedError(Exception):
    """Raised when database provisioning fails."""

    def __init__(self, database_name: str, reason: str):
        self.database_name = database_name
        self.reason = reason
        super().__init__(f"Failed to provision database '{database_name}': {reason}")


class ProvisionDatabaseService:
    """
    Application service for provisioning new database instances.

    Responsibilities:
    - Validate database name
    - Check for duplicate names
    - Generate secure credentials
    - Create Kubernetes resources (Secret, Service, StatefulSet)
    - Wait for database to become ready
    - Verify database health
    - Update aggregate state
    - Persist database instance

    This is the primary use case orchestrator for User Story 1.
    """

    def __init__(
        self,
        repository: "IDatabaseInstanceRepository",
        credential_generator: CredentialGeneratorService,
        statefulset_manager: "StatefulSetManager",
        service_manager: "ServiceManager",
        secret_manager: "SecretManager",
        health_checker: "HealthChecker",
    ):
        """
        Initialize the provision database service.

        Args:
            repository: Repository for database instance persistence
            credential_generator: Service for generating secure credentials
            statefulset_manager: Manager for Kubernetes StatefulSet operations
            service_manager: Manager for Kubernetes Service operations
            secret_manager: Manager for Kubernetes Secret operations
            health_checker: Service for database health verification
        """
        self._repository = repository
        self._credential_generator = credential_generator
        self._statefulset_manager = statefulset_manager
        self._service_manager = service_manager
        self._secret_manager = secret_manager
        self._health_checker = health_checker

    async def provision(self, database_name: str) -> DatabaseInstance:
        """
        Provision a new database instance.

        Workflow:
        1. Validate database name (via DatabaseName value object)
        2. Check if database already exists (enforce uniqueness invariant)
        3. Create DatabaseInstance aggregate in PROVISIONING state
        4. Generate secure credentials
        5. Create Kubernetes Secret with credentials
        6. Create Kubernetes Service (headless) for database access
        7. Create Kubernetes StatefulSet with PostgreSQL pod
        8. Wait for StatefulSet to become ready (60s timeout per SC-001)
        9. Run health check to verify database is accessible
        10. Transition aggregate to RUNNING state
        11. Persist aggregate to repository
        12. Return provisioned DatabaseInstance

        Args:
            database_name: Name for the new database (3-63 chars, alphanumeric + hyphens/underscores)

        Returns:
            DatabaseInstance: The provisioned database instance in RUNNING state

        Raises:
            ValueError: If database name is invalid
            DatabaseAlreadyExistsError: If database with this name already exists
            ProvisioningFailedError: If provisioning fails (K8s error, timeout, health check failure)
        """
        ctx = {"database_name": database_name, "operation": "provision"}
        logger.info("Provisioning started", extra=ctx)

        try:
            # Step 1: Validate name (ValueError raised if invalid)
            name = DatabaseName(database_name)

            # Step 2: Check for duplicates (enforce name uniqueness invariant)
            if await self._repository.exists_by_name(database_name):
                logger.warning(
                    "Provision rejected: database already exists",
                    extra={**ctx, "reason": "duplicate_name"},
                )
                raise DatabaseAlreadyExistsError(database_name)

            # Step 3: Create aggregate in PROVISIONING state
            instance = DatabaseInstance(name=name)
            logger.info(
                "DatabaseInstance aggregate created",
                extra={**ctx, "instance_id": str(instance.id), "state": "provisioning"},
            )

            # Save initial state (PROVISIONING)
            await self._repository.save(instance)

            # Step 4: Generate credentials
            credentials = self._credential_generator.generate_credentials()
            logger.info("Credentials generated", extra=ctx)

            # Step 5: Create Kubernetes Secret
            try:
                await self._secret_manager.create_secret(
                    database_name=database_name,
                    credentials=credentials,
                )
                logger.info(
                    "Kubernetes Secret created",
                    extra={**ctx, "secret_name": f"postgres-{database_name}-credentials"},
                )
            except Exception as e:
                error_msg = f"Failed to create Kubernetes Secret: {str(e)}"
                logger.error(
                    "Kubernetes Secret creation failed",
                    extra={**ctx, "error": str(e), "step": "create_secret"},
                )
                instance.mark_as_failed(error_msg)
                await self._repository.save(instance)
                raise ProvisioningFailedError(database_name, error_msg)

            # Step 6: Create Kubernetes Service (headless)
            try:
                await self._service_manager.create_service(database_name=database_name)
                logger.info(
                    "Kubernetes Service created",
                    extra={**ctx, "service_name": f"postgres-{database_name}"},
                )
            except Exception as e:
                error_msg = f"Failed to create Kubernetes Service: {str(e)}"
                logger.error(
                    "Kubernetes Service creation failed",
                    extra={**ctx, "error": str(e), "step": "create_service"},
                )
                instance.mark_as_failed(error_msg)
                await self._repository.save(instance)
                raise ProvisioningFailedError(database_name, error_msg)

            # Step 7: Create Kubernetes StatefulSet
            try:
                await self._statefulset_manager.create_statefulset(
                    database_name=database_name,
                    credentials_secret_name=f"postgres-{database_name}-credentials",
                )
                logger.info(
                    "Kubernetes StatefulSet created",
                    extra={**ctx, "statefulset_name": f"postgres-{database_name}"},
                )
            except Exception as e:
                error_msg = f"Failed to create Kubernetes StatefulSet: {str(e)}"
                logger.error(
                    "Kubernetes StatefulSet creation failed",
                    extra={**ctx, "error": str(e), "step": "create_statefulset"},
                )
                instance.mark_as_failed(error_msg)
                await self._repository.save(instance)
                raise ProvisioningFailedError(database_name, error_msg)

            # Step 8: Wait for StatefulSet to become ready (60s timeout)
            try:
                is_ready = await self._statefulset_manager.wait_for_ready(
                    database_name=database_name,
                    timeout_seconds=60,
                )
                if not is_ready:
                    error_msg = "Database did not become ready within 60 seconds (timeout)"
                    logger.error(
                        "StatefulSet readiness timeout",
                        extra={**ctx, "timeout_seconds": 60, "step": "wait_for_ready"},
                    )
                    instance.mark_as_failed(error_msg)
                    await self._repository.save(instance)
                    raise ProvisioningFailedError(database_name, error_msg)
                logger.info("StatefulSet ready", extra={**ctx, "step": "wait_for_ready"})
            except ProvisioningFailedError:
                raise  # Re-raise if already handled
            except Exception as e:
                error_msg = f"Error waiting for database ready state: {str(e)}"
                logger.error(
                    "Error waiting for StatefulSet ready",
                    extra={**ctx, "error": str(e), "step": "wait_for_ready"},
                )
                instance.mark_as_failed(error_msg)
                await self._repository.save(instance)
                raise ProvisioningFailedError(database_name, error_msg)

            # Step 9: Build connection info
            connection_info = ConnectionInfo(
                host=f"postgres-{database_name}.{settings.kubernetes_namespace}.svc.cluster.local",
                port=5432,
                database="postgres",
            )

            # Step 10: Run health check (skippable for local dev outside cluster)
            if settings.skip_provision_health_check:
                logger.warning(
                    "Skipping post-provision health check (SKIP_PROVISION_HEALTH_CHECK=true)",
                    extra={**ctx, "step": "health_check"},
                )
            else:
                try:
                    is_healthy = await self._health_checker.check_health(
                        connection_info=connection_info,
                        credentials=credentials,
                    )
                    if not is_healthy:
                        error_msg = "Database health check failed after provisioning"
                        logger.error(
                            "Post-provision health check failed",
                            extra={**ctx, "step": "health_check"},
                        )
                        instance.mark_as_failed(error_msg)
                        await self._repository.save(instance)
                        raise ProvisioningFailedError(database_name, error_msg)
                    logger.info("Health check passed", extra={**ctx, "step": "health_check"})
                except ProvisioningFailedError:
                    raise  # Re-raise if already handled
                except Exception as e:
                    error_msg = f"Error during health check: {str(e)}"
                    logger.error(
                        "Health check error",
                        extra={**ctx, "error": str(e), "step": "health_check"},
                    )
                    instance.mark_as_failed(error_msg)
                    await self._repository.save(instance)
                    raise ProvisioningFailedError(database_name, error_msg)

            # Step 11: Transition to RUNNING state
            instance.mark_as_running(
                connection_info=connection_info,
                credentials=credentials,
            )
            logger.info(
                "Database transitioned to RUNNING",
                extra={**ctx, "instance_id": str(instance.id), "state": "running"},
            )

            # Step 12: Persist updated state
            await self._repository.save(instance)
            logger.info("Provisioning complete", extra={**ctx, "state": "running"})

            return instance

        except (ValueError, DatabaseAlreadyExistsError, ProvisioningFailedError):
            # Re-raise expected exceptions
            raise
        except Exception as e:
            # Catch any unexpected exceptions
            logger.exception(
                "Unexpected error during provisioning",
                extra={**ctx, "error": str(e)},
            )
            raise ProvisioningFailedError(
                database_name,
                f"Unexpected error: {str(e)}",
            )
