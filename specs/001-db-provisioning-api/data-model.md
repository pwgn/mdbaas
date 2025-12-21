# Data Model: Database Provisioning API

**Feature**: Database Provisioning API
**Branch**: 001-db-provisioning-api
**Date**: 2025-12-20

## Overview

This document defines the data models and schemas for the database provisioning API. It includes domain entities, database schemas, Pydantic request/response models, and validation rules derived from functional requirements.

## Domain Entities

### DatabaseInstance

Represents a provisioned PostgreSQL database instance managed by the platform.

**Attributes**:
- `id` (UUID): Unique identifier for the database instance
- `name` (string): Human-readable database name (unique, 3-63 characters, alphanumeric + hyphens + underscores)
- `state` (enum): Current lifecycle state - one of: `provisioning`, `running`, `error`, `stopped`
- `created_at` (datetime): Timestamp when provisioning was requested
- `updated_at` (datetime): Timestamp of last state change
- `connection_host` (string): Kubernetes service DNS name for connecting to the database
- `connection_port` (integer): PostgreSQL port (default: 5432)
- `username` (string): Generated database username
- `password_hash` (string): Hashed password (never expose plaintext in responses except on initial creation)
- `last_health_check` (datetime, nullable): Timestamp of most recent health check
- `health_status` (boolean, nullable): Result of last health check (true = healthy, false = unhealthy, null = not checked)
- `error_message` (string, nullable): Error details if state is `error`

**Validation Rules** (from FR-003):
- `name`: Must match regex `^[a-zA-Z0-9_-]{3,63}$`
- `name`: Must be unique across all database instances
- `state`: Must be one of the allowed enum values
- `connection_host`: Format `postgres-{name}.postgres.{namespace}.svc.cluster.local`

**State Transitions**:
```
[Create Request] → provisioning
provisioning → running (when StatefulSet ready and health check passes)
provisioning → error (on timeout or Kubernetes API error)
running → error (on health check failure)
```

---

## Database Schema (SQLAlchemy)

```python
from sqlalchemy import Column, String, Integer, DateTime, Boolean, Enum, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import uuid
import enum

Base = declarative_base()

class DatabaseState(str, enum.Enum):
    PROVISIONING = "provisioning"
    RUNNING = "running"
    ERROR = "error"
    STOPPED = "stopped"

class DatabaseInstance(Base):
    __tablename__ = "database_instances"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(63), unique=True, nullable=False, index=True)
    state = Column(Enum(DatabaseState), nullable=False, default=DatabaseState.PROVISIONING)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    connection_host = Column(String(255), nullable=False)
    connection_port = Column(Integer, nullable=False, default=5432)
    username = Column(String(64), nullable=False)
    password_hash = Column(String(255), nullable=False)  # bcrypt hash
    last_health_check = Column(DateTime, nullable=True)
    health_status = Column(Boolean, nullable=True)
    error_message = Column(Text, nullable=True)
```

**Indexes**:
- Primary key on `id`
- Unique index on `name` (for fast duplicate detection per FR-004)
- Index on `state` (for filtering lists by state)

---

## Pydantic Schemas (API Request/Response)

### CreateDatabaseRequest

Request payload for creating a new database instance.

```python
from pydantic import BaseModel, Field, validator
import re

class CreateDatabaseRequest(BaseModel):
    name: str = Field(
        ...,
        min_length=3,
        max_length=63,
        description="Database name (3-63 chars, alphanumeric + hyphens + underscores)"
    )

    @validator('name')
    def validate_name(cls, v):
        if not re.match(r'^[a-zA-Z0-9_-]{3,63}$', v):
            raise ValueError('Name must contain only alphanumeric characters, hyphens, and underscores')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "name": "my-app-db"
            }
        }
```

---

### CreateDatabaseResponse

Response payload after successful database creation (FR-005: returns connection info).

```python
from pydantic import BaseModel
from datetime import datetime
from uuid import UUID

class CreateDatabaseResponse(BaseModel):
    id: UUID
    name: str
    state: str  # Will be "provisioning" or "running"
    created_at: datetime
    connection_info: ConnectionInfo

    class Config:
        json_schema_extra = {
            "example": {
                "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                "name": "my-app-db",
                "state": "running",
                "created_at": "2025-12-20T10:00:00Z",
                "connection_info": {
                    "host": "postgres-my-app-db.postgres.default.svc.cluster.local",
                    "port": 5432,
                    "database": "postgres",
                    "username": "user_a1b2c3d4",
                    "password": "SecureP@ssw0rd1234"
                }
            }
        }

class ConnectionInfo(BaseModel):
    host: str
    port: int
    database: str = "postgres"  # Default postgres database
    username: str
    password: str  # Only returned on creation, never on status/list
```

---

### DatabaseStatusResponse

Response payload for status queries (FR-007).

```python
from pydantic import BaseModel
from datetime import datetime
from uuid import UUID
from typing import Optional

class DatabaseStatusResponse(BaseModel):
    id: UUID
    name: str
    state: str  # "provisioning", "running", "error", "stopped"
    created_at: datetime
    updated_at: datetime
    connection_host: str
    connection_port: int
    last_health_check: Optional[datetime]
    health_status: Optional[bool]
    error_message: Optional[str]

    class Config:
        json_schema_extra = {
            "example": {
                "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                "name": "my-app-db",
                "state": "running",
                "created_at": "2025-12-20T10:00:00Z",
                "updated_at": "2025-12-20T10:01:30Z",
                "connection_host": "postgres-my-app-db.postgres.default.svc.cluster.local",
                "connection_port": 5432,
                "last_health_check": "2025-12-20T10:01:30Z",
                "health_status": true,
                "error_message": null
            }
        }
```

**Note**: Credentials are NOT included in status responses (security best practice).

---

### DatabaseListResponse

Response payload for listing all databases (FR-008).

```python
from pydantic import BaseModel
from typing import List
from datetime import datetime
from uuid import UUID

class DatabaseSummary(BaseModel):
    id: UUID
    name: str
    state: str
    created_at: datetime
    health_status: Optional[bool]

class DatabaseListResponse(BaseModel):
    databases: List[DatabaseSummary]
    total: int

    class Config:
        json_schema_extra = {
            "example": {
                "databases": [
                    {
                        "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                        "name": "my-app-db",
                        "state": "running",
                        "created_at": "2025-12-20T10:00:00Z",
                        "health_status": true
                    },
                    {
                        "id": "b2c3d4e5-f6g7-8901-bcde-f12345678901",
                        "name": "another-db",
                        "state": "provisioning",
                        "created_at": "2025-12-20T11:00:00Z",
                        "health_status": null
                    }
                ],
                "total": 2
            }
        }
```

---

### ErrorResponse

Standard error response for all API errors (FR-010).

```python
from pydantic import BaseModel
from typing import Optional

class ErrorResponse(BaseModel):
    error: str
    message: str
    details: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "error": "DuplicateDatabaseName",
                "message": "A database with the name 'my-app-db' already exists",
                "details": "Database names must be unique. Choose a different name or delete the existing database."
            }
        }
```

**Common Error Types**:
- `InvalidDatabaseName`: Name validation failed (FR-003)
- `DuplicateDatabaseName`: Name already exists (FR-004)
- `ProvisioningFailed`: Kubernetes operation failed
- `DatabaseNotFound`: Status/delete for non-existent database
- `ProvisioningTimeout`: Database didn't become ready within 60 seconds

---

## Kubernetes Resource Models

These are not stored in the metadata database but are generated dynamically.

### StatefulSet Specification

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres-{database_name}
  namespace: postgres
  labels:
    app: postgres
    database: {database_name}
    managed-by: pgaas
spec:
  serviceName: postgres-{database_name}
  replicas: 1
  selector:
    matchLabels:
      app: postgres
      database: {database_name}
  template:
    metadata:
      labels:
        app: postgres
        database: {database_name}
    spec:
      containers:
      - name: postgres
        image: postgres:15
        ports:
        - containerPort: 5432
          name: postgres
        env:
        - name: POSTGRES_USER
          valueFrom:
            secretKeyRef:
              name: postgres-{database_name}-credentials
              key: username
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-{database_name}-credentials
              key: password
        - name: POSTGRES_DB
          value: postgres
        volumeMounts:
        - name: postgres-data
          mountPath: /var/lib/postgresql/data
  volumeClaimTemplates:
  - metadata:
      name: postgres-data
    spec:
      accessModes: [ "ReadWriteOnce" ]
      resources:
        requests:
          storage: 10Gi  # Default for MVP
```

### Service Specification (Headless)

```yaml
apiVersion: v1
kind: Service
metadata:
  name: postgres-{database_name}
  namespace: postgres
  labels:
    app: postgres
    database: {database_name}
    managed-by: pgaas
spec:
  clusterIP: None  # Headless service
  selector:
    app: postgres
    database: {database_name}
  ports:
  - port: 5432
    targetPort: 5432
    name: postgres
```

### Secret Specification

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: postgres-{database_name}-credentials
  namespace: postgres
  labels:
    app: postgres
    database: {database_name}
    managed-by: pgaas
type: Opaque
stringData:
  username: {generated_username}
  password: {generated_password}
```

---

## Validation Rules Summary

| Field | Rule | Error Code |
|-------|------|------------|
| `name` | 3-63 characters | InvalidDatabaseName |
| `name` | Alphanumeric + `-` + `_` only | InvalidDatabaseName |
| `name` | Must be unique | DuplicateDatabaseName |
| `state` | Must be valid enum value | InternalError |
| `connection_host` | Must be valid DNS name | InternalError |
| `connection_port` | Must be 1-65535 | InternalError |

---

## Relationships and Dependencies

```
CreateDatabaseRequest
  ↓ (validated)
DatabaseInstance (created with state=provisioning)
  ↓ (triggers)
Kubernetes Resources (StatefulSet, Service, Secret)
  ↓ (watch for readiness)
DatabaseInstance (updated to state=running)
  ↓ (health check)
DatabaseInstance (health_status updated)
```

---

## Next Steps

- Proceed to OpenAPI contract generation in `contracts/openapi.yaml`
- Use these schemas as the single source of truth for API implementation
- Write contract tests to validate request/response against schemas
