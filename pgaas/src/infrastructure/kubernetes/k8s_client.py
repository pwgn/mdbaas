"""
Kubernetes client wrapper and factory.

This module provides the Kubernetes client configuration and lifecycle management
for interacting with the Kubernetes API.
"""

from typing import AsyncGenerator

from kubernetes_asyncio import client, config
from kubernetes_asyncio.client import ApiClient

from src.config.settings import settings


# Global API client instance (initialized on startup)
_api_client: ApiClient | None = None


async def init_kubernetes() -> None:
    """
    Initialize Kubernetes API client.

    This should be called once during application startup (in FastAPI lifespan).

    Configuration:
        - In-cluster config: Loads from service account when running in Kubernetes
        - Kubeconfig: Loads from file for local development
    """
    global _api_client

    if settings.kubernetes_in_cluster:
        # Running inside Kubernetes cluster - use in-cluster config
        config.load_incluster_config()
    else:
        # Local development - use kubeconfig file
        await config.load_kube_config(config_file=settings.kubernetes_config_file)

    _api_client = ApiClient()


async def close_kubernetes() -> None:
    """
    Close Kubernetes API client and release resources.

    This should be called during application shutdown (in FastAPI lifespan).
    """
    global _api_client
    if _api_client:
        await _api_client.close()


def get_core_v1_api() -> client.CoreV1Api:
    """
    Get Kubernetes CoreV1Api client for managing core resources.

    Returns:
        CoreV1Api: Client for managing Services, Secrets, PVCs, Pods, etc.

    Raises:
        RuntimeError: If Kubernetes client not initialized

    Usage:
        core_api = get_core_v1_api()
        await core_api.create_namespaced_service(namespace, service_manifest)
    """
    if _api_client is None:
        raise RuntimeError(
            "Kubernetes client not initialized. Call init_kubernetes() first."
        )
    return client.CoreV1Api(_api_client)


def get_apps_v1_api() -> client.AppsV1Api:
    """
    Get Kubernetes AppsV1Api client for managing workload resources.

    Returns:
        AppsV1Api: Client for managing Deployments, StatefulSets, DaemonSets, etc.

    Raises:
        RuntimeError: If Kubernetes client not initialized

    Usage:
        apps_api = get_apps_v1_api()
        await apps_api.create_namespaced_stateful_set(namespace, statefulset_manifest)
    """
    if _api_client is None:
        raise RuntimeError(
            "Kubernetes client not initialized. Call init_kubernetes() first."
        )
    return client.AppsV1Api(_api_client)


def get_k8s_client() -> ApiClient:
    """
    Get the Kubernetes API client.

    Returns:
        ApiClient: Kubernetes API client instance

    Raises:
        RuntimeError: If Kubernetes client not initialized

    Usage in FastAPI route:
        @router.post("/databases")
        async def create_database(
            k8s_client: ApiClient = Depends(get_k8s_client)
        ):
            # client automatically injected
            ...
    """
    if _api_client is None:
        raise RuntimeError(
            "Kubernetes client not initialized. Call init_kubernetes() first."
        )
    return _api_client


async def get_kubernetes_client_dependency() -> AsyncGenerator[tuple[client.CoreV1Api, client.AppsV1Api], None]:
    """
    FastAPI dependency for injecting Kubernetes clients.

    Yields:
        Tuple of (CoreV1Api, AppsV1Api) clients

    Usage in route:
        @router.post("/databases")
        async def create_database(
            k8s_clients: tuple[client.CoreV1Api, client.AppsV1Api] = Depends(get_kubernetes_client_dependency)
        ):
            core_api, apps_api = k8s_clients
            # clients automatically injected
            ...
    """
    yield (get_core_v1_api(), get_apps_v1_api())
