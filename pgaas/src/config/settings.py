"""
Application configuration using Pydantic BaseSettings.

Configuration follows the 12-factor app methodology:
- All config via environment variables
- Different configs for different environments (dev, staging, production)
- Sensible defaults for development
- No secrets in code (loaded from environment)
"""

from typing import Literal
from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    All settings can be overridden via environment variables.
    Example: DATABASE_URL=postgresql://... python main.py

    For local development, create a .env file:
        DATABASE_URL=postgresql://user:pass@localhost:5432/pgaas_metadata
        KUBERNETES_NAMESPACE=default
        API_HOST=0.0.0.0
        API_PORT=8000
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application metadata
    app_name: str = Field(
        default="PGaaS",
        description="Application name displayed in API docs"
    )
    app_version: str = Field(
        default="0.1.0",
        description="Application version"
    )
    environment: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Deployment environment"
    )

    # API Server Configuration
    api_host: str = Field(
        default="0.0.0.0",
        description="Host to bind API server to"
    )
    api_port: int = Field(
        default=8000,
        ge=1024,
        le=65535,
        description="Port to bind API server to"
    )
    api_workers: int = Field(
        default=4,
        ge=1,
        description="Number of Uvicorn workers (production mode)"
    )
    api_reload: bool = Field(
        default=True,
        description="Enable auto-reload on code changes (development only)"
    )

    # Database Configuration (for metadata persistence)
    database_url: PostgresDsn = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/pgaas_metadata",
        description="PostgreSQL connection URL for metadata storage"
    )
    database_pool_size: int = Field(
        default=10,
        ge=1,
        description="Database connection pool size"
    )
    database_max_overflow: int = Field(
        default=20,
        ge=0,
        description="Maximum connection pool overflow"
    )
    database_echo: bool = Field(
        default=False,
        description="Echo SQL queries to logs (development only)"
    )

    # Kubernetes Configuration
    kubernetes_namespace: str = Field(
        default="default",
        description="Kubernetes namespace for database instances"
    )
    kubernetes_config_file: str | None = Field(
        default=None,
        description="Path to kubeconfig file (None = in-cluster config)"
    )
    kubernetes_in_cluster: bool = Field(
        default=False,
        description="Use in-cluster Kubernetes config (True when running in K8s)"
    )

    # Database Provisioning Configuration
    database_image: str = Field(
        default="postgres:15",
        description="PostgreSQL Docker image for provisioned databases"
    )
    database_storage_class: str = Field(
        default="standard",
        description="Kubernetes StorageClass for database PVCs"
    )
    database_storage_size: str = Field(
        default="10Gi",
        description="Default storage size for database PVCs"
    )
    database_provisioning_timeout: int = Field(
        default=60,
        ge=1,
        description="Maximum time (seconds) to wait for database provisioning (SC-001)"
    )
    database_cpu_request: str = Field(
        default="100m",
        description="CPU request for database pods"
    )
    database_memory_request: str = Field(
        default="256Mi",
        description="Memory request for database pods"
    )
    database_cpu_limit: str = Field(
        default="1000m",
        description="CPU limit for database pods"
    )
    database_memory_limit: str = Field(
        default="1Gi",
        description="Memory limit for database pods"
    )

    # Development overrides
    skip_provision_health_check: bool = Field(
        default=False,
        description=(
            "Skip the post-provision health check. Use for local dev when the API "
            "runs outside the cluster and cannot reach cluster-internal services. "
            "NEVER enable in production."
        )
    )

    # Security Configuration
    credential_username_length: int = Field(
        default=16,
        ge=8,
        description="Length of auto-generated database usernames"
    )
    credential_password_length: int = Field(
        default=32,
        ge=16,
        description="Length of auto-generated database passwords (min 32 per spec)"
    )

    # Logging Configuration
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Application log level"
    )
    log_format: Literal["json", "text"] = Field(
        default="json",
        description="Log output format (json for production, text for development)"
    )

    # CORS Configuration (for browser-based API clients)
    cors_enabled: bool = Field(
        default=True,
        description="Enable CORS middleware"
    )
    cors_origins: list[str] = Field(
        default=["*"],
        description="Allowed CORS origins (use specific domains in production)"
    )

    @property
    def database_url_str(self) -> str:
        """Get database URL as string for SQLAlchemy."""
        return str(self.database_url)

    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment == "development"

    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"


# Global settings instance
# Import this in other modules: from src.config.settings import settings
settings = Settings()
