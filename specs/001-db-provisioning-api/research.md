# Research: Database Provisioning API

**Feature**: Database Provisioning API
**Branch**: 001-db-provisioning-api
**Date**: 2025-12-20

## Purpose

This document captures research findings and technical decisions made during the planning phase. It resolves unknowns from the Technical Context and establishes best practices for implementing the database provisioning service.

## Research Areas

### 0. Python Package Management (uv)

**Question**: What's the best way to manage Python dependencies and virtual environments?

**Decision**: Use uv as the package manager

**Rationale**:
- 10-100x faster than pip/poetry (written in Rust)
- Automatic virtual environment management (no manual venv creation)
- Uses standard pyproject.toml (not a proprietary format)
- Built-in lock file support (uv.lock) for reproducible builds
- Replaces pip, pip-tools, virtualenv, and more in a single tool
- Better dependency resolution than pip
- Active development by Astral (creators of ruff)

**Alternatives Considered**:
- **pip + virtualenv**: Traditional but slow, no lock file, manual venv management
- **poetry**: Better than pip but slower, adds abstraction layer
- **pipenv**: Slow, less actively maintained

**Usage**:
```bash
# Initialize project
uv init

# Add dependencies
uv add fastapi kubernetes-asyncio
uv add --dev pytest

# Install all dependencies
uv sync

# Run commands in virtual environment
uv run uvicorn src.api.main:app
uv run pytest
```

**References**:
- uv documentation: https://docs.astral.sh/uv/

---

### 1. Kubernetes PostgreSQL Provisioning Patterns

**Question**: What is the best way to dynamically provision PostgreSQL instances in Kubernetes?

**Decision**: Use StatefulSet with headless Service and PersistentVolumeClaim templates

**Rationale**:
- StatefulSets provide stable network identity and persistent storage
- Each database instance gets a predictable DNS name (e.g., `postgres-dbname-0.postgres-dbname.namespace.svc.cluster.local`)
- Headless Service enables direct pod-to-pod communication
- PVC templates automatically create storage for each StatefulSet replica
- Supports ordered deployment and scaling (though we'll use single replica for MVP)

**Alternatives Considered**:
- **Deployment + PVC**: Rejected because Deployments don't guarantee stable network identity or ordered provisioning
- **Postgres Operator (Zalando, Crunchy)**: Rejected for MVP complexity; operators add learning overhead and hide underlying mechanics. Good for production, but MVP focuses on understanding fundamentals
- **Helm chart per database**: Rejected due to overhead of managing hundreds of Helm releases

**Implementation Notes**:
- Store StatefulSet template as Jinja2/Python template in code
- Parameterize: database name, storage size, postgres version, credentials (stored as Secret)
- Use label selectors to track which resources belong to which database instance

**References**:
- Kubernetes StatefulSet documentation: https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/
- PostgreSQL on Kubernetes patterns: https://www.postgresql.org/docs/current/high-availability.html

---

### 2. Metadata Storage Strategy

**Question**: Where should we store database instance metadata (name, credentials, state, creation time)?

**Decision**: Use PostgreSQL database for metadata persistence (separate from provisioned instances)

**Rationale**:
- Aligns with "dogfooding" principle: use PostgreSQL to manage PostgreSQL
- Provides ACID guarantees for concurrent provisioning requests
- Supports complex queries for listing and filtering
- Easy backup and recovery of control plane data
- Python ecosystem has excellent PostgreSQL support (SQLAlchemy, psycopg2)

**Alternatives Considered**:
- **Kubernetes ConfigMaps/Secrets**: Rejected because they're not designed for structured data queries and lack transaction support
- **etcd directly**: Rejected due to additional operational complexity and lack of Python-friendly client libraries
- **SQLite**: Rejected because it doesn't support concurrent writes well, which is needed for production readiness

**Implementation Notes**:
- Use SQLAlchemy ORM for database interactions
- Schema: `database_instances` table with columns: id (UUID), name (unique), state (enum), created_at, updated_at, connection_host, connection_port, username, password_hash
- Store credentials encrypted or hashed (research encryption at rest for future iteration)
- Consider alembic for schema migrations in future features

**References**:
- SQLAlchemy documentation: https://docs.sqlalchemy.org/
- FastAPI with SQLAlchemy: https://fastapi.tiangolo.com/tutorial/sql-databases/

---

### 3. Secure Credential Generation

**Question**: How should we generate secure, unique credentials for each database?

**Decision**: Use Python's `secrets` module for cryptographically secure random generation

**Rationale**:
- `secrets` module is purpose-built for security-sensitive operations
- Generates passwords with sufficient entropy (20-32 characters, alphanumeric + symbols)
- Part of Python standard library (no external dependencies)
- Username can be generated as `user_<uuid4>` for uniqueness

**Alternatives Considered**:
- **Fixed credentials**: Rejected for obvious security reasons
- **User-provided credentials**: Rejected for MVP to reduce complexity and ensure consistency
- **Vault/secrets manager integration**: Deferred to future feature; adds operational complexity

**Implementation Notes**:
```python
import secrets
import string
import uuid

def generate_username():
    return f"user_{uuid.uuid4().hex[:8]}"

def generate_password(length=24):
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(alphabet) for _ in range(length))
```
- Store credentials in Kubernetes Secret for each database instance
- Return credentials to user once upon creation (do not expose in list/status endpoints)
- Future: integrate with HashiCorp Vault or AWS Secrets Manager

**References**:
- Python secrets module: https://docs.python.org/3/library/secrets.html
- OWASP password guidance: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html

---

### 4. FastAPI + Kubernetes Client Integration

**Question**: What is the best way to integrate Kubernetes Python client with FastAPI async patterns?

**Decision**: Use `kubernetes_asyncio` library for non-blocking Kubernetes operations

**Rationale**:
- FastAPI is built on async/await (ASGI with uvicorn/hypercorn)
- Official `kubernetes` client is synchronous and would block the event loop
- `kubernetes_asyncio` provides same API but with async support
- Enables concurrent request handling without thread pools

**Alternatives Considered**:
- **Sync kubernetes client + ThreadPoolExecutor**: Works but adds complexity and resource overhead
- **Background tasks with sync client**: Possible but complicates error handling and status tracking

**Implementation Notes**:
- Use `kubernetes_asyncio.client.CoreV1Api()` for creating Services, PVCs
- Use `kubernetes_asyncio.client.AppsV1Api()` for creating StatefulSets
- Wrap Kubernetes operations in try/except to handle API errors gracefully
- Use FastAPI dependency injection for Kubernetes client lifecycle management

**References**:
- kubernetes_asyncio: https://github.com/tomplus/kubernetes_asyncio
- FastAPI async support: https://fastapi.tiangolo.com/async/

---

### 5. Database State Machine

**Question**: What states should a database instance transition through, and how do we track them?

**Decision**: Implement state machine with states: `provisioning`, `running`, `error`, `stopped`

**Rationale**:
- Clear state transitions help users understand database lifecycle
- Enables retry logic for failed provisioning
- Supports future features (stopping/starting, deleting)

**State Transitions**:
```
[Create Request] → provisioning
provisioning → running (StatefulSet ready)
provisioning → error (timeout or K8s error)
running → stopped (future: manual stop)
running → error (health check failure)
error → provisioning (future: retry)
```

**Implementation Notes**:
- Store state in metadata database
- Use Kubernetes watch API to detect when StatefulSet becomes ready
- Update state asynchronously (background task or webhook)
- For MVP, provisioning is synchronous (wait for ready before returning)
- Timeout after 60 seconds per success criteria SC-001

**References**:
- State machine patterns: https://refactoring.guru/design-patterns/state
- Kubernetes watch API: https://kubernetes.io/docs/reference/using-api/api-concepts/#efficient-detection-of-changes

---

### 6. Health Check Strategy

**Question**: How should we verify that a provisioned database is actually accessible?

**Decision**: TCP connection test + PostgreSQL-specific health query

**Rationale**:
- Pod ready state only indicates container is up, not that PostgreSQL accepts connections
- Simple TCP check confirms network connectivity
- `SELECT 1` query confirms PostgreSQL is accepting SQL commands

**Implementation Notes**:
- Use `psycopg2` to establish connection with generated credentials
- Health check runs after StatefulSet reports ready
- For status endpoint: include last health check timestamp and result
- Future: more sophisticated checks (replication lag, disk usage, etc.)

**Alternatives Considered**:
- **Only rely on pod status**: Rejected because pod can be running but PostgreSQL not ready
- **Only TCP check**: Rejected because port can be open but PostgreSQL not accepting commands

```python
import psycopg2

def health_check(host, port, user, password, dbname):
    try:
        conn = psycopg2.connect(
            host=host, port=port, user=user, password=password, dbname=dbname, connect_timeout=5
        )
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        return False
```

**References**:
- psycopg2 documentation: https://www.psycopg.org/docs/
- PostgreSQL health checks: https://www.postgresql.org/docs/current/monitoring.html

---

### 7. Testing Strategy in Kubernetes

**Question**: How do we test Kubernetes operations locally without a production cluster?

**Decision**: Use `kind` (Kubernetes in Docker) for local integration testing

**Rationale**:
- kind creates real Kubernetes cluster in Docker containers
- Fast cluster creation (~30 seconds)
- Supports LoadBalancer services (unlike minikube without additional setup)
- CI/CD friendly (runs in GitHub Actions, GitLab CI)
- Tests run against real Kubernetes API (not mocks)

**Alternatives Considered**:
- **Mock Kubernetes client**: Rejected because mocks don't catch integration issues
- **Minikube**: Works but slower to start and more resource intensive
- **Remote test cluster**: Rejected for local development workflow

**Implementation Notes**:
- Create kind cluster in pytest fixture with session scope
- Teardown cluster after test suite completes
- Use namespace per test to isolate resources
- Tag integration tests with `@pytest.mark.integration` to skip in CI if needed

**References**:
- kind documentation: https://kind.sigs.k8s.io/
- Testing Kubernetes operators: https://sdk.operatorframework.io/docs/building-operators/golang/testing/

---

### 8. OpenAPI Contract Generation

**Question**: How do we ensure API implementation matches OpenAPI specification?

**Decision**: FastAPI auto-generates OpenAPI spec; use contract tests to validate compliance

**Rationale**:
- FastAPI automatically generates OpenAPI 3.0 spec from Pydantic models and route definitions
- Reduces manual sync between spec and code
- Contract tests use tools like `schemathesis` to validate spec compliance

**Implementation Notes**:
- Define Pydantic models for all request/response schemas
- Use FastAPI's type hints to auto-generate spec
- Export OpenAPI spec: `app.openapi()` → save to `contracts/openapi.yaml`
- Contract tests: load spec, generate test cases, validate responses match schema

**Alternatives Considered**:
- **Manual OpenAPI spec**: Rejected because it drifts from implementation
- **Spec-first codegen**: Considered but rejected for MVP complexity

```python
# Export OpenAPI spec
from fastapi import FastAPI
import yaml

app = FastAPI()
# ... define routes ...

with open("contracts/openapi.yaml", "w") as f:
    yaml.dump(app.openapi(), f)
```

**References**:
- FastAPI OpenAPI support: https://fastapi.tiangolo.com/tutorial/metadata/
- schemathesis: https://schemathesis.readthedocs.io/

---

## Summary of Key Decisions

| Decision Area | Choice | Rationale |
|---------------|--------|-----------|
| Database Provisioning | Kubernetes StatefulSet + PVC | Stable identity, persistent storage, standard pattern |
| Metadata Storage | PostgreSQL with SQLAlchemy | ACID guarantees, query support, dogfooding |
| Credentials | Python `secrets` module | Cryptographically secure, standard library |
| Async Integration | kubernetes_asyncio | Non-blocking, matches FastAPI async patterns |
| State Management | State machine (provisioning/running/error/stopped) | Clear lifecycle, supports future features |
| Health Checks | TCP + PostgreSQL query | Verifies actual database availability |
| Local Testing | kind (Kubernetes in Docker) | Fast, real K8s API, CI-friendly |
| API Contract | FastAPI auto-generation + contract tests | Reduces drift, auto-documentation |

## Next Steps

Proceed to Phase 1:
1. Generate `data-model.md` with entity schemas
2. Create OpenAPI contract in `contracts/openapi.yaml`
3. Write `quickstart.md` with hands-on examples
4. Update agent context with technology decisions
