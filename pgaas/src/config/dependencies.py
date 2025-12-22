"""
Dependency injection helpers for FastAPI.

This module provides dependency injection functions that FastAPI uses to inject
services, repositories, and clients into route handlers. This enables clean
separation of concerns and makes testing easier (can inject mocks).
"""

from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession

# These imports will be available once we implement the actual services
# For now, we'll define the structure


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency that provides a database session for each request.

    Yields:
        AsyncSession: SQLAlchemy async session for database operations

    Usage in FastAPI route:
        @router.post("/databases")
        async def create_database(
            db: AsyncSession = Depends(get_db_session)
        ):
            # db session automatically injected and closed after request
            ...

    Note:
        Implementation will be completed when we set up the database session
        factory in T016 (src/infrastructure/persistence/database.py).
    """
    # Placeholder - will be implemented after database setup
    # from src.infrastructure.persistence.database import get_session
    # async with get_session() as session:
    #     yield session
    raise NotImplementedError("Database session factory not yet implemented")


async def get_database_instance_repository():
    """
    Dependency that provides DatabaseInstance repository.

    Returns:
        IDatabaseInstanceRepository: Repository for DatabaseInstance aggregates

    Usage in FastAPI route:
        @router.post("/databases")
        async def create_database(
            repo: IDatabaseInstanceRepository = Depends(get_database_instance_repository)
        ):
            # repository automatically injected
            ...

    Note:
        Implementation will be completed when we implement the repository in
        T044 (src/infrastructure/persistence/database_instance_repository.py).
    """
    # Placeholder - will be implemented after repository implementation
    # from src.infrastructure.persistence.database_instance_repository import (
    #     DatabaseInstanceRepository
    # )
    # db_session = await get_db_session()
    # return DatabaseInstanceRepository(db_session)
    raise NotImplementedError("DatabaseInstance repository not yet implemented")


async def get_kubernetes_client():
    """
    Dependency that provides Kubernetes client.

    Returns:
        K8s client wrapper for managing Kubernetes resources

    Usage in FastAPI route:
        @router.post("/databases")
        async def create_database(
            k8s_client = Depends(get_kubernetes_client)
        ):
            # Kubernetes client automatically injected
            ...

    Note:
        Implementation will be completed when we implement the K8s client in
        T019 (src/infrastructure/kubernetes/k8s_client.py).
    """
    # Placeholder - will be implemented after K8s client implementation
    # from src.infrastructure.kubernetes.k8s_client import get_k8s_client
    # return await get_k8s_client()
    raise NotImplementedError("Kubernetes client not yet implemented")


async def get_provision_database_service():
    """
    Dependency that provides ProvisionDatabaseService application service.

    Returns:
        ProvisionDatabaseService: Application service for provisioning databases

    Usage in FastAPI route:
        @router.post("/databases")
        async def create_database(
            service: ProvisionDatabaseService = Depends(get_provision_database_service)
        ):
            # service automatically injected with all dependencies
            result = await service.provision(name)
            ...

    Note:
        Implementation will be completed when we implement the application
        service in T041 (src/application/services/provision_database_service.py).
    """
    # Placeholder - will be implemented after application service implementation
    # from src.application.services.provision_database_service import (
    #     ProvisionDatabaseService
    # )
    # repo = await get_database_instance_repository()
    # k8s_client = await get_kubernetes_client()
    # return ProvisionDatabaseService(repo, k8s_client)
    raise NotImplementedError("ProvisionDatabaseService not yet implemented")


async def get_get_database_status_service():
    """
    Dependency that provides GetDatabaseStatusService application service.

    Returns:
        GetDatabaseStatusService: Application service for querying database status

    Usage in FastAPI route:
        @router.get("/databases/{name}")
        async def get_database_status(
            name: str,
            service: GetDatabaseStatusService = Depends(get_get_database_status_service)
        ):
            # service automatically injected
            status = await service.get_status(name)
            ...

    Note:
        Implementation will be completed when we implement the application
        service in T064 (src/application/services/get_database_status_service.py).
    """
    raise NotImplementedError("GetDatabaseStatusService not yet implemented")


async def get_list_databases_service():
    """
    Dependency that provides ListDatabasesService application service.

    Returns:
        ListDatabasesService: Application service for listing all databases

    Usage in FastAPI route:
        @router.get("/databases")
        async def list_databases(
            service: ListDatabasesService = Depends(get_list_databases_service)
        ):
            # service automatically injected
            databases = await service.list_all()
            ...

    Note:
        Implementation will be completed when we implement the application
        service in T075 (src/application/services/list_databases_service.py).
    """
    raise NotImplementedError("ListDatabasesService not yet implemented")
