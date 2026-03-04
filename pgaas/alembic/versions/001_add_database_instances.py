"""Add database_instances table

Revision ID: 001_add_database_instances
Revises:
Create Date: 2025-12-21 00:00:00.000000

Creates the core persistence table for DatabaseInstance aggregates,
along with the database_state_enum PostgreSQL type and the indexes
required for efficient duplicate-name detection and state filtering.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# ---------------------------------------------------------------------------
# Alembic revision metadata
# ---------------------------------------------------------------------------

revision: str = "001_add_database_instances"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ---------------------------------------------------------------------------
# Upgrade
# ---------------------------------------------------------------------------


def upgrade() -> None:
    # 1. Create the enum type used for the 'state' column
    # Use raw DDL to avoid SQLAlchemy double-creation issues with async drivers
    op.execute("CREATE TYPE database_state_enum AS ENUM ('provisioning', 'running', 'error', 'stopped')")

    # 2. Create the database_instances table
    op.create_table(
        "database_instances",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column(
            "name",
            sa.String(length=63),
            nullable=False,
            comment="Unique database name (3-63 chars, alphanumeric + hyphens + underscores)",
        ),
        sa.Column(
            "state",
            postgresql.ENUM(
                "provisioning",
                "running",
                "error",
                "stopped",
                name="database_state_enum",
                create_type=False,
            ),
            nullable=False,
            comment="Current lifecycle state",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            comment="When provisioning was requested",
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            comment="Last state change timestamp",
        ),
        sa.Column(
            "connection_host",
            sa.String(length=255),
            nullable=False,
            comment="Kubernetes Service DNS name for database access",
        ),
        sa.Column(
            "connection_port",
            sa.Integer(),
            nullable=False,
            comment="PostgreSQL port",
        ),
        sa.Column(
            "username",
            sa.String(length=64),
            nullable=False,
            comment="Generated database username",
        ),
        sa.Column(
            "password_hash",
            sa.String(length=255),
            nullable=False,
            comment="Bcrypt hash of generated password",
        ),
        sa.Column(
            "last_health_check",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Timestamp of most recent health check",
        ),
        sa.Column(
            "health_status",
            sa.Boolean(),
            nullable=True,
            comment="Result of last health check (true=healthy, false=unhealthy, null=not checked)",
        ),
        sa.Column(
            "error_message",
            sa.Text(),
            nullable=True,
            comment="Error details if state is ERROR",
        ),
    )

    # 3. Unique index on name (fast duplicate detection, FR-004)
    op.create_index(
        "ix_database_instances_name",
        "database_instances",
        ["name"],
        unique=True,
    )

    # 4. Index on state (filter by state)
    op.create_index(
        "ix_database_instances_state",
        "database_instances",
        ["state"],
        unique=False,
    )

    # 5. Composite index for filtering by state + ordering by creation time
    op.create_index(
        "ix_database_instances_state_created_at",
        "database_instances",
        ["state", "created_at"],
        unique=False,
    )


# ---------------------------------------------------------------------------
# Downgrade
# ---------------------------------------------------------------------------


def downgrade() -> None:
    op.drop_index(
        "ix_database_instances_state_created_at",
        table_name="database_instances",
    )
    op.drop_index(
        "ix_database_instances_state",
        table_name="database_instances",
    )
    op.drop_index(
        "ix_database_instances_name",
        table_name="database_instances",
    )

    op.drop_table("database_instances")

    database_state_enum = postgresql.ENUM(
        "provisioning",
        "running",
        "error",
        "stopped",
        name="database_state_enum",
    )
    database_state_enum.drop(op.get_bind(), checkfirst=True)
