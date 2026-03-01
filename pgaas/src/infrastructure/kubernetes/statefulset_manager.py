"""
StatefulSetManager for creating and managing PostgreSQL StatefulSets in Kubernetes.

This manager creates StatefulSets with proper resource limits, persistent volumes,
and waits for them to become ready.
"""

import asyncio
import logging
from typing import Optional

from kubernetes_asyncio import client
from kubernetes_asyncio.client.exceptions import ApiException

from src.config.settings import settings

logger = logging.getLogger(__name__)


class StatefulSetManager:
    """
    Manages Kubernetes StatefulSet operations for PostgreSQL databases.

    Responsibilities:
    - Create StatefulSet with PostgreSQL container
    - Configure resource limits (CPU, memory)
    - Configure persistent volume claims
    - Wait for StatefulSet to become ready (with timeout)
    - Handle Kubernetes API errors
    """

    def __init__(self, api_client: client.ApiClient):
        """
        Initialize StatefulSetManager.

        Args:
            api_client: Kubernetes API client for making requests
        """
        self._api_client = api_client
        self._apps_v1_api = client.AppsV1Api(api_client)

    async def create_statefulset(
        self,
        database_name: str,
        credentials_secret_name: str,
    ) -> None:
        """
        Create a StatefulSet for a PostgreSQL database instance.

        Creates a StatefulSet with:
        - Single replica (MVP - no HA)
        - PostgreSQL 15 container
        - Persistent volume for data
        - Resource limits
        - Credentials from Secret

        Args:
            database_name: Name of the database (used for StatefulSet name)
            credentials_secret_name: Name of Secret containing DB credentials

        Raises:
            ApiException: If Kubernetes API call fails
        """
        statefulset_name = f"postgres-{database_name}"
        namespace = settings.kubernetes_namespace

        # Define StatefulSet manifest
        statefulset = client.V1StatefulSet(
            api_version="apps/v1",
            kind="StatefulSet",
            metadata=client.V1ObjectMeta(
                name=statefulset_name,
                namespace=namespace,
                labels={
                    "app": "postgres",
                    "database": database_name,
                    "managed-by": "pgaas",
                },
            ),
            spec=client.V1StatefulSetSpec(
                service_name=statefulset_name,  # Must match Service name
                replicas=1,  # MVP: single instance (no HA)
                selector=client.V1LabelSelector(
                    match_labels={
                        "app": "postgres",
                        "database": database_name,
                    }
                ),
                template=client.V1PodTemplateSpec(
                    metadata=client.V1ObjectMeta(
                        labels={
                            "app": "postgres",
                            "database": database_name,
                            "managed-by": "pgaas",
                        }
                    ),
                    spec=client.V1PodSpec(
                        containers=[
                            client.V1Container(
                                name="postgres",
                                image=settings.database_image,
                                ports=[
                                    client.V1ContainerPort(
                                        container_port=5432,
                                        name="postgres",
                                    )
                                ],
                                env=[
                                    client.V1EnvVar(
                                        name="POSTGRES_USER",
                                        value_from=client.V1EnvVarSource(
                                            secret_key_ref=client.V1SecretKeySelector(
                                                name=credentials_secret_name,
                                                key="username",
                                            )
                                        ),
                                    ),
                                    client.V1EnvVar(
                                        name="POSTGRES_PASSWORD",
                                        value_from=client.V1EnvVarSource(
                                            secret_key_ref=client.V1SecretKeySelector(
                                                name=credentials_secret_name,
                                                key="password",
                                            )
                                        ),
                                    ),
                                    client.V1EnvVar(
                                        name="POSTGRES_DB",
                                        value="postgres",  # Default database
                                    ),
                                    client.V1EnvVar(
                                        name="PGDATA",
                                        value="/var/lib/postgresql/data/pgdata",
                                    ),
                                ],
                                volume_mounts=[
                                    client.V1VolumeMount(
                                        name="postgres-data",
                                        mount_path="/var/lib/postgresql/data",
                                    )
                                ],
                                resources=client.V1ResourceRequirements(
                                    requests={
                                        "cpu": settings.database_cpu_request,
                                        "memory": settings.database_memory_request,
                                    },
                                    limits={
                                        "cpu": settings.database_cpu_limit,
                                        "memory": settings.database_memory_limit,
                                    },
                                ),
                            )
                        ]
                    ),
                ),
                volume_claim_templates=[
                    client.V1PersistentVolumeClaim(
                        metadata=client.V1ObjectMeta(
                            name="postgres-data",
                        ),
                        spec=client.V1PersistentVolumeClaimSpec(
                            access_modes=["ReadWriteOnce"],
                            storage_class_name=settings.database_storage_class,
                            resources=client.V1ResourceRequirements(
                                requests={
                                    "storage": settings.database_storage_size,
                                }
                            ),
                        ),
                    )
                ],
            ),
        )

        try:
            await self._apps_v1_api.create_namespaced_stateful_set(
                namespace=namespace,
                body=statefulset,
            )
            logger.info(f"Created StatefulSet: {statefulset_name} in namespace {namespace}")
        except ApiException as e:
            logger.error(f"Failed to create StatefulSet {statefulset_name}: {e}")
            raise

    async def wait_for_ready(
        self,
        database_name: str,
        timeout_seconds: int = 60,
    ) -> bool:
        """
        Wait for a StatefulSet to become ready.

        Polls the StatefulSet status every 2 seconds until:
        - All replicas are ready (success)
        - Timeout is reached (failure)

        Args:
            database_name: Name of the database
            timeout_seconds: Maximum time to wait (default: 60s per SC-001)

        Returns:
            True if StatefulSet became ready, False if timeout

        Raises:
            ApiException: If Kubernetes API call fails
        """
        statefulset_name = f"postgres-{database_name}"
        namespace = settings.kubernetes_namespace

        logger.info(f"Waiting for StatefulSet {statefulset_name} to become ready (timeout: {timeout_seconds}s)")

        start_time = asyncio.get_event_loop().time()
        poll_interval = 2  # seconds

        while True:
            # Check timeout
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed >= timeout_seconds:
                logger.warning(f"Timeout waiting for StatefulSet {statefulset_name} to become ready")
                return False

            try:
                # Get StatefulSet status
                statefulset = await self._apps_v1_api.read_namespaced_stateful_set(
                    name=statefulset_name,
                    namespace=namespace,
                )

                status = statefulset.status
                ready_replicas = status.ready_replicas or 0
                replicas = statefulset.spec.replicas or 1

                logger.debug(f"StatefulSet {statefulset_name}: {ready_replicas}/{replicas} replicas ready")

                # Check if all replicas are ready
                if ready_replicas == replicas:
                    logger.info(f"StatefulSet {statefulset_name} is ready")
                    return True

                # Wait before next poll
                await asyncio.sleep(poll_interval)

            except ApiException as e:
                logger.error(f"Error checking StatefulSet {statefulset_name} status: {e}")
                raise
