"""
Pydantic schemas for database API endpoints.

These DTOs (Data Transfer Objects) map between HTTP requests/responses
and domain models. They provide validation and serialization.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator
import re


class CreateDatabaseRequest(BaseModel):
    """
    Request schema for creating a new database instance.

    Validates database name according to FR-003:
    - Length: 3-63 characters
    - Characters: Alphanumeric, hyphens, underscores only
    """

    name: str = Field(
        ...,
        min_length=3,
        max_length=63,
        description="Database name (3-63 chars, alphanumeric + hyphens + underscores)",
        examples=["my-app-db", "production_db", "test-database-123"],
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate database name format."""
        if not re.match(r"^[a-zA-Z0-9_-]{3,63}$", v):
            raise ValueError(
                "Database name must contain only alphanumeric characters, hyphens, and underscores"
            )
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"name": "my-app-db"},
                {"name": "production_database"},
                {"name": "test_db_123"},
            ]
        }
    }


class ConnectionInfo(BaseModel):
    """
    Connection information for accessing a database.

    Contains all details needed to connect to a provisioned database.
    """

    host: str = Field(
        ...,
        description="Kubernetes Service DNS name for database access",
        examples=["postgres-my-app-db.postgres.default.svc.cluster.local"],
    )
    port: int = Field(
        ...,
        description="PostgreSQL port",
        ge=1,
        le=65535,
        examples=[5432],
    )
    database: str = Field(
        ...,
        description="Database name",
        examples=["postgres"],
    )
    username: str = Field(
        ...,
        description="Generated database username",
        examples=["user_abc123"],
    )
    password: str = Field(
        ...,
        description="Generated database password (only returned on creation)",
        examples=["SecureP@ssw0rd1234567890123456789"],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "host": "postgres-my-app-db.postgres.default.svc.cluster.local",
                    "port": 5432,
                    "database": "postgres",
                    "username": "user_a1b2c3d4",
                    "password": "SecureP@ssw0rd1234567890123456789",
                }
            ]
        }
    }


class CreateDatabaseResponse(BaseModel):
    """
    Response schema for successful database creation.

    Returns database details and connection information.
    """

    id: UUID = Field(
        ...,
        description="Unique identifier for the database instance",
    )
    name: str = Field(
        ...,
        description="Database name",
    )
    state: str = Field(
        ...,
        description="Current lifecycle state (provisioning, running, error, stopped)",
    )
    created_at: datetime = Field(
        ...,
        description="When provisioning was requested (UTC)",
    )
    connection_info: ConnectionInfo = Field(
        ...,
        description="Connection details for accessing the database",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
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
                        "password": "SecureP@ssw0rd1234567890123456789",
                    },
                }
            ]
        }
    }


class DatabaseStatusResponse(BaseModel):
    """
    Response schema for database status queries.

    Returns database details WITHOUT credentials (security).
    """

    id: UUID = Field(
        ...,
        description="Unique identifier for the database instance",
    )
    name: str = Field(
        ...,
        description="Database name",
    )
    state: str = Field(
        ...,
        description="Current lifecycle state (provisioning, running, error, stopped)",
    )
    created_at: datetime = Field(
        ...,
        description="When provisioning was requested (UTC)",
    )
    updated_at: datetime = Field(
        ...,
        description="When last state change occurred (UTC)",
    )
    connection_host: str = Field(
        ...,
        description="Kubernetes Service DNS name",
    )
    connection_port: int = Field(
        ...,
        description="PostgreSQL port",
    )
    last_health_check: Optional[datetime] = Field(
        None,
        description="When last health check was performed (UTC)",
    )
    health_status: Optional[bool] = Field(
        None,
        description="Result of last health check (true=healthy, false=unhealthy, null=not checked)",
    )
    error_message: Optional[str] = Field(
        None,
        description="Error details if state is ERROR",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                    "name": "my-app-db",
                    "state": "running",
                    "created_at": "2025-12-23T10:00:00Z",
                    "updated_at": "2025-12-23T10:01:30Z",
                    "connection_host": "postgres-my-app-db.postgres.default.svc.cluster.local",
                    "connection_port": 5432,
                    "last_health_check": "2025-12-23T10:05:00Z",
                    "health_status": True,
                    "error_message": None,
                }
            ]
        }
    }


class DatabaseSummary(BaseModel):
    """
    Summary information for a database (used in list responses).

    Contains essential details without sensitive information.
    """

    id: UUID = Field(
        ...,
        description="Unique identifier for the database instance",
    )
    name: str = Field(
        ...,
        description="Database name",
    )
    state: str = Field(
        ...,
        description="Current lifecycle state",
    )
    created_at: datetime = Field(
        ...,
        description="When provisioning was requested (UTC)",
    )
    health_status: Optional[bool] = Field(
        None,
        description="Result of last health check",
    )


class DatabaseListResponse(BaseModel):
    """
    Response schema for listing all databases.

    Returns array of database summaries.
    """

    databases: list[DatabaseSummary] = Field(
        ...,
        description="List of all database instances",
    )
    total: int = Field(
        ...,
        description="Total number of databases",
        ge=0,
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "databases": [
                        {
                            "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                            "name": "my-app-db",
                            "state": "running",
                            "created_at": "2025-12-23T10:00:00Z",
                            "health_status": True,
                        },
                        {
                            "id": "b2c3d4e5-f6g7-8901-bcde-f12345678901",
                            "name": "another-db",
                            "state": "provisioning",
                            "created_at": "2025-12-23T11:00:00Z",
                            "health_status": None,
                        },
                    ],
                    "total": 2,
                }
            ]
        }
    }


class ErrorResponse(BaseModel):
    """
    Standard error response for all API errors.

    Provides consistent error format across all endpoints.
    """

    error: str = Field(
        ...,
        description="Error type/code",
        examples=["InvalidDatabaseName", "DuplicateDatabaseName", "ProvisioningFailed"],
    )
    message: str = Field(
        ...,
        description="Human-readable error message",
        examples=["Database name must be 3-63 characters"],
    )
    details: Optional[str] = Field(
        None,
        description="Additional error details (only in development mode)",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "error": "DuplicateDatabaseName",
                    "message": "A database with the name 'my-app-db' already exists",
                    "details": "Database names must be unique. Choose a different name or delete the existing database.",
                }
            ]
        }
    }
