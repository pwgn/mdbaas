"""
SecretManager for creating Kubernetes Secrets to store database credentials.

Secrets provide secure storage for sensitive data like database passwords.
"""

import base64
import logging

from kubernetes_asyncio import client
from kubernetes_asyncio.client.exceptions import ApiException

from src.config.settings import settings
from src.domain.model.value_objects import DatabaseCredentials

logger = logging.getLogger(__name__)


class SecretManager:
    """
    Manages Kubernetes Secret operations for PostgreSQL database credentials.

    Responsibilities:
    - Create Secret with database credentials
    - Encode credentials in base64 (Kubernetes requirement)
    - Handle Kubernetes API errors
    """

    def __init__(self, api_client: client.ApiClient):
        """
        Initialize SecretManager.

        Args:
            api_client: Kubernetes API client for making requests
        """
        self._api_client = api_client
        self._core_v1_api = client.CoreV1Api(api_client)

    async def create_secret(
        self,
        database_name: str,
        credentials: DatabaseCredentials,
    ) -> None:
        """
        Create a Secret containing database credentials.

        Creates a Secret with:
        - username: Database username
        - password: Database password

        Both values are base64-encoded as required by Kubernetes.

        Args:
            database_name: Name of the database (used for Secret name)
            credentials: DatabaseCredentials value object with username/password

        Raises:
            ApiException: If Kubernetes API call fails
        """
        secret_name = f"postgres-{database_name}-credentials"
        namespace = settings.kubernetes_namespace

        # Encode credentials in base64 (Kubernetes Secret requirement)
        username_encoded = base64.b64encode(credentials.username.encode("utf-8")).decode("utf-8")
        password_encoded = base64.b64encode(credentials.password.encode("utf-8")).decode("utf-8")

        # Define Secret manifest
        secret = client.V1Secret(
            api_version="v1",
            kind="Secret",
            metadata=client.V1ObjectMeta(
                name=secret_name,
                namespace=namespace,
                labels={
                    "app": "postgres",
                    "database": database_name,
                    "managed-by": "pgaas",
                },
            ),
            type="Opaque",
            data={
                "username": username_encoded,
                "password": password_encoded,
            },
        )

        try:
            await self._core_v1_api.create_namespaced_secret(
                namespace=namespace,
                body=secret,
            )
            logger.info(f"Created Secret: {secret_name} in namespace {namespace}")
        except ApiException as e:
            logger.error(f"Failed to create Secret {secret_name}: {e}")
            raise
