"""
ServiceManager for creating headless Kubernetes Services for PostgreSQL instances.

Headless services provide stable DNS names for direct pod-to-pod communication.
"""

import logging

from kubernetes_asyncio import client
from kubernetes_asyncio.client.exceptions import ApiException

from src.config.settings import settings

logger = logging.getLogger(__name__)


class ServiceManager:
    """
    Manages Kubernetes Service operations for PostgreSQL databases.

    Responsibilities:
    - Create headless Service for stable DNS names
    - Configure service selector to match StatefulSet pods
    - Handle Kubernetes API errors
    """

    def __init__(self, api_client: client.ApiClient):
        """
        Initialize ServiceManager.

        Args:
            api_client: Kubernetes API client for making requests
        """
        self._api_client = api_client
        self._core_v1_api = client.CoreV1Api(api_client)

    async def create_service(self, database_name: str) -> None:
        """
        Create a headless Service for a PostgreSQL database instance.

        Creates a headless Service (ClusterIP: None) that provides:
        - Stable DNS name: postgres-{database_name}.{namespace}.svc.cluster.local
        - Direct pod access without load balancing
        - DNS records for individual pods

        Args:
            database_name: Name of the database (used for Service name)

        Raises:
            ApiException: If Kubernetes API call fails
        """
        service_name = f"postgres-{database_name}"
        namespace = settings.kubernetes_namespace

        # Define Service manifest
        service = client.V1Service(
            api_version="v1",
            kind="Service",
            metadata=client.V1ObjectMeta(
                name=service_name,
                namespace=namespace,
                labels={
                    "app": "postgres",
                    "database": database_name,
                    "managed-by": "pgaas",
                },
            ),
            spec=client.V1ServiceSpec(
                cluster_ip="None",  # Headless service
                selector={
                    "app": "postgres",
                    "database": database_name,
                },
                ports=[
                    client.V1ServicePort(
                        port=5432,
                        target_port=5432,
                        protocol="TCP",
                        name="postgres",
                    )
                ],
            ),
        )

        try:
            await self._core_v1_api.create_namespaced_service(
                namespace=namespace,
                body=service,
            )
            logger.info(f"Created headless Service: {service_name} in namespace {namespace}")
        except ApiException as e:
            logger.error(f"Failed to create Service {service_name}: {e}")
            raise
