"""
API routes for database provisioning operations.

Implements endpoints for creating, querying, and listing database instances.
"""

import logging
from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.presentation.api.schemas.database_schemas import (
    CreateDatabaseRequest,
    CreateDatabaseResponse,
    ConnectionInfo as ConnectionInfoDTO,
    ErrorResponse,
)
from src.application.services.provision_database_service import (
    ProvisionDatabaseService,
    DatabaseAlreadyExistsError,
    ProvisioningFailedError,
)
from src.domain.services.credential_generator import CredentialGeneratorService
from src.infrastructure.persistence.database import get_db_session
from src.infrastructure.persistence.database_instance_repository import DatabaseInstanceRepository
from src.infrastructure.kubernetes.statefulset_manager import StatefulSetManager
from src.infrastructure.kubernetes.service_manager import ServiceManager
from src.infrastructure.kubernetes.secret_manager import SecretManager
from src.infrastructure.persistence.health_checker import HealthChecker
from src.infrastructure.kubernetes.k8s_client import get_k8s_client

logger = logging.getLogger(__name__)

router = APIRouter()


def get_provision_service(
    db_session: AsyncSession = Depends(get_db_session),
    k8s_client = Depends(get_k8s_client),
) -> ProvisionDatabaseService:
    """
    Dependency injection for ProvisionDatabaseService.

    Creates all required dependencies and returns configured service.
    """
    # Create infrastructure services
    repository = DatabaseInstanceRepository(db_session)
    credential_generator = CredentialGeneratorService()
    statefulset_manager = StatefulSetManager(k8s_client)
    service_manager = ServiceManager(k8s_client)
    secret_manager = SecretManager(k8s_client)
    health_checker = HealthChecker()

    # Create and return application service
    return ProvisionDatabaseService(
        repository=repository,
        credential_generator=credential_generator,
        statefulset_manager=statefulset_manager,
        service_manager=service_manager,
        secret_manager=secret_manager,
        health_checker=health_checker,
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=CreateDatabaseResponse,
    responses={
        201: {
            "description": "Database created successfully",
            "model": CreateDatabaseResponse,
        },
        400: {
            "description": "Invalid database name",
            "model": ErrorResponse,
        },
        409: {
            "description": "Database with this name already exists",
            "model": ErrorResponse,
        },
        500: {
            "description": "Provisioning failed",
            "model": ErrorResponse,
        },
    },
    summary="Create new database instance",
    description=(
        "Provision a new PostgreSQL database instance with auto-generated credentials. "
        "The database will be created in Kubernetes with persistent storage. "
        "This endpoint waits for the database to become ready before returning (up to 60 seconds). "
        "Credentials are only returned once upon creation - save them securely!"
    ),
)
async def create_database(
    request: CreateDatabaseRequest,
    provision_service: ProvisionDatabaseService = Depends(get_provision_service),
) -> CreateDatabaseResponse:
    """
    Create a new database instance.

    Args:
        request: Database creation request with name
        provision_service: Injected provisioning service

    Returns:
        CreateDatabaseResponse: Database details with connection info and credentials

    Raises:
        HTTPException 400: Invalid database name
        HTTPException 409: Database with this name already exists
        HTTPException 500: Provisioning failed

    Example:
        POST /databases
        {
            "name": "my-app-db"
        }

        Returns:
        {
            "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "name": "my-app-db",
            "state": "running",
            "created_at": "2025-12-23T10:00:00Z",
            "connection_info": {
                "host": "postgres-my-app-db.postgres.default.svc.cluster.local",
                "port": 5432,
                "database": "postgres",
                "username": "user_a1b2c3d4",
                "password": "SecureP@ssw0rd1234567890123456789"
            }
        }
    """
    try:
        logger.info(f"API request to create database: {request.name}")

        # Call application service
        instance = await provision_service.provision(request.name)

        # Map domain model to DTO
        response = CreateDatabaseResponse(
            id=instance.id,
            name=instance.name.value,
            state=instance.state.value,
            created_at=instance.created_at,
            connection_info=ConnectionInfoDTO(
                host=instance.connection_info.host,
                port=instance.connection_info.port,
                database=instance.connection_info.database,
                username=instance.credentials.username,
                password=instance.credentials.password,
            ),
        )

        logger.info(f"Successfully created database: {request.name}")
        return response

    except ValueError as e:
        # Invalid database name
        logger.warning(f"Invalid database name: {request.name}: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "InvalidDatabaseName",
                "message": str(e),
                "details": "Database name must be 3-63 characters, alphanumeric with hyphens and underscores only",
            },
        )

    except DatabaseAlreadyExistsError as e:
        # Duplicate database name
        logger.warning(f"Database already exists: {request.name}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "DuplicateDatabaseName",
                "message": str(e),
                "details": "Database names must be unique. Choose a different name.",
            },
        )

    except ProvisioningFailedError as e:
        # Provisioning failed
        logger.error(f"Provisioning failed for database: {request.name}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "ProvisioningFailed",
                "message": f"Failed to provision database: {e.reason}",
                "details": str(e),
            },
        )

    except Exception as e:
        # Unexpected error
        logger.exception(f"Unexpected error provisioning database: {request.name}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "InternalServerError",
                "message": "An unexpected error occurred during provisioning",
                "details": str(e),
            },
        )
