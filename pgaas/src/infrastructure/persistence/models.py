"""
SQLAlchemy ORM models for metadata persistence.

IMPORTANT: These are infrastructure-layer ORM models, separate from domain models.
The domain layer has NO knowledge of SQLAlchemy. Repository implementations map
between domain models (DatabaseInstance) and ORM models (DatabaseInstanceORM).
"""

import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    Boolean,
    Text,
    Index,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID, ENUM as PgEnum
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy ORM models.

    All models inherit from this base to share metadata and configuration.
    """
    pass


class DatabaseStateEnum(str, enum.Enum):
    """
    Database lifecycle states (ORM enum).

    Maps to domain DatabaseState value object.
    """
    PROVISIONING = "provisioning"
    RUNNING = "running"
    ERROR = "error"
    STOPPED = "stopped"


class DatabaseInstanceORM(Base):
    """
    ORM model for DatabaseInstance aggregate persistence.

    This model is ONLY used in the infrastructure layer for persistence.
    The domain layer works with DatabaseInstance aggregate (domain model).
    The repository maps between DatabaseInstanceORM and DatabaseInstance.

    Schema Design:
        - id: Primary key (UUID)
        - name: Unique index for fast duplicate detection (per FR-004)
        - state: Index for filtering by state
        - created_at, updated_at: Timestamps for audit
        - connection_host, connection_port: Connection information
        - username, password_hash: Credentials (hashed)
        - last_health_check, health_status: Health monitoring
        - error_message: Diagnostic information for failed instances
    """

    __tablename__ = "database_instances"

    # Primary key
    id = Column(
        PostgreSQLUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        nullable=False,
    )

    # Business key (unique)
    name = Column(
        String(63),
        unique=True,
        nullable=False,
        index=True,
        comment="Unique database name (3-63 chars, alphanumeric + hyphens + underscores)",
    )

    # Lifecycle state
    state = Column(
        PgEnum(DatabaseStateEnum, name="database_state_enum", create_type=False,
               values_callable=lambda obj: [e.value for e in obj]),
        nullable=False,
        default=DatabaseStateEnum.PROVISIONING,
        index=True,
        comment="Current lifecycle state",
    )

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        comment="When provisioning was requested",
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        comment="Last state change timestamp",
    )

    # Connection information
    connection_host = Column(
        String(255),
        nullable=False,
        comment="Kubernetes Service DNS name for database access",
    )

    connection_port = Column(
        Integer,
        nullable=False,
        default=5432,
        comment="PostgreSQL port",
    )

    # Credentials (stored hashed for security)
    username = Column(
        String(64),
        nullable=False,
        comment="Generated database username",
    )

    password_hash = Column(
        String(255),
        nullable=False,
        comment="Bcrypt hash of generated password",
    )

    # Health monitoring
    last_health_check = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp of most recent health check",
    )

    health_status = Column(
        Boolean,
        nullable=True,
        comment="Result of last health check (true=healthy, false=unhealthy, null=not checked)",
    )

    # Error tracking
    error_message = Column(
        Text,
        nullable=True,
        comment="Error details if state is ERROR",
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<DatabaseInstanceORM(id={self.id}, name={self.name}, state={self.state})>"


# Indexes for query optimization
# Composite index for filtering by state and ordering by creation time
Index(
    "ix_database_instances_state_created_at",
    DatabaseInstanceORM.state,
    DatabaseInstanceORM.created_at,
)
