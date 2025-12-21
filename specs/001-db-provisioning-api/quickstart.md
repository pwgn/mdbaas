# Quickstart: Database Provisioning API

**Feature**: Database Provisioning API
**Branch**: 001-db-provisioning-api
**Last Updated**: 2025-12-20

## Overview

This quickstart guide provides hands-on examples for provisioning and managing PostgreSQL databases using the PGaaS API. You'll learn how to create database instances, check their status, and list all databases—all through simple HTTP requests.

**Learning Goals**:
- Understand the database provisioning workflow
- Learn how to interact with the RESTful API
- Explore database lifecycle states
- Practice Kubernetes-backed database management

## Prerequisites

Before starting, ensure you have:

1. **Kubernetes cluster** (local or remote):
   - kind (recommended for local): `kind create cluster`
   - minikube: `minikube start`
   - Or access to a remote cluster with `kubectl` configured

2. **API service deployed** (covered in section below)

3. **Tools installed**:
   - `uv` (Python package manager): `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - `curl` or `httpie` for API requests
   - `kubectl` for Kubernetes inspection
   - `psql` (PostgreSQL client) for database connection testing

## Step 1: Deploy the API Service Locally

**Option A: Local Development (without Kubernetes)**

```bash
# Clone the repository
cd pgaas/

# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies (uv creates virtual environment automatically)
uv sync

# Set environment variables
export PGAAS_METADATA_DB_HOST=localhost
export PGAAS_METADATA_DB_PORT=5432
export PGAAS_METADATA_DB_NAME=pgaas_metadata
export PGAAS_METADATA_DB_USER=pgaas
export PGAAS_METADATA_DB_PASSWORD=changeme

# Run metadata database (Docker)
docker run -d --name pgaas-metadata \
  -e POSTGRES_DB=pgaas_metadata \
  -e POSTGRES_USER=pgaas \
  -e POSTGRES_PASSWORD=changeme \
  -p 5432:5432 \
  postgres:15

# Start the API service (uv run automatically uses the virtual environment)
uv run uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

**Option B: Deploy to Kubernetes (kind)**

```bash
# Create kind cluster
kind create cluster --name pgaas-demo

# Build and load Docker image
docker build -t pgaas-api:latest .
kind load docker-image pgaas-api:latest --name pgaas-demo

# Deploy API service and metadata database
kubectl apply -f k8s/api-service/

# Port-forward to access API locally
kubectl port-forward -n default svc/pgaas-api 8000:8000
```

**Verify API is running**:

```bash
curl http://localhost:8000/health

# Expected response:
# {"status": "healthy", "timestamp": "2025-12-20T10:00:00Z"}
```

---

## Step 2: Create Your First Database

Let's provision a new PostgreSQL database named `my-first-db`.

**Request**:

```bash
curl -X POST http://localhost:8000/databases \
  -H "Content-Type: application/json" \
  -d '{"name": "my-first-db"}'
```

**Response** (example):

```json
{
  "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "name": "my-first-db",
  "state": "running",
  "created_at": "2025-12-20T10:00:00Z",
  "connection_info": {
    "host": "postgres-my-first-db.postgres.default.svc.cluster.local",
    "port": 5432,
    "database": "postgres",
    "username": "user_a1b2c3d4",
    "password": "SecureP@ssw0rd1234"
  }
}
```

**What just happened?**

1. API validated the database name (`my-first-db` matches naming rules)
2. Generated secure credentials (`user_a1b2c3d4` / `SecureP@ssw0rd1234`)
3. Created Kubernetes resources:
   - StatefulSet (`postgres-my-first-db`)
   - Service (`postgres-my-first-db`)
   - Secret (`postgres-my-first-db-credentials`)
   - PersistentVolumeClaim (for data storage)
4. Waited for PostgreSQL to become ready (~30-60 seconds)
5. Ran health check to confirm database is accessible
6. Returned connection details

**Important**: Save the credentials! They're only returned once. You'll need them to connect to the database.

---

## Step 3: Connect to Your Database

Use the connection info from the previous step to connect with `psql`.

**From within the Kubernetes cluster** (recommended for testing):

```bash
# Start a psql pod
kubectl run psql-client --rm -it --image=postgres:15 -- \
  psql -h postgres-my-first-db.postgres.default.svc.cluster.local \
       -U user_a1b2c3d4 \
       -d postgres

# Enter password when prompted: SecureP@ssw0rd1234
```

**From outside the cluster** (requires port-forward):

```bash
# Port-forward the database service
kubectl port-forward -n postgres svc/postgres-my-first-db 5432:5432

# Connect with psql
psql -h localhost -U user_a1b2c3d4 -d postgres
```

**Test the connection**:

```sql
-- Check PostgreSQL version
SELECT version();

-- Create a test table
CREATE TABLE test (id SERIAL PRIMARY KEY, message TEXT);

-- Insert data
INSERT INTO test (message) VALUES ('Hello from PGaaS!');

-- Query data
SELECT * FROM test;
```

---

## Step 4: Check Database Status

Query the status of your database to see its current state and health.

**Request**:

```bash
curl http://localhost:8000/databases/my-first-db
```

**Response**:

```json
{
  "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "name": "my-first-db",
  "state": "running",
  "created_at": "2025-12-20T10:00:00Z",
  "updated_at": "2025-12-20T10:01:30Z",
  "connection_host": "postgres-my-first-db.postgres.default.svc.cluster.local",
  "connection_port": 5432,
  "last_health_check": "2025-12-20T10:05:00Z",
  "health_status": true,
  "error_message": null
}
```

**Understanding the Response**:

- `state`: Current lifecycle state (provisioning, running, error, stopped)
- `health_status`: Result of last health check (true = healthy, false = unhealthy, null = not checked)
- `last_health_check`: When the last health check ran
- `error_message`: Details if the database is in error state (null = no errors)

**Note**: Credentials are NOT returned in status queries (security best practice).

---

## Step 5: List All Databases

View all databases managed by the platform.

**Request**:

```bash
curl http://localhost:8000/databases
```

**Response**:

```json
{
  "databases": [
    {
      "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "name": "my-first-db",
      "state": "running",
      "created_at": "2025-12-20T10:00:00Z",
      "health_status": true
    }
  ],
  "total": 1
}
```

---

## Step 6: Create Multiple Databases

Let's create a few more databases to see concurrent provisioning in action.

**Create three databases in parallel**:

```bash
# Terminal 1
curl -X POST http://localhost:8000/databases \
  -H "Content-Type: application/json" \
  -d '{"name": "app-dev-db"}'

# Terminal 2
curl -X POST http://localhost:8000/databases \
  -H "Content-Type: application/json" \
  -d '{"name": "app-staging-db"}'

# Terminal 3
curl -X POST http://localhost:8000/databases \
  -H "Content-Type: application/json" \
  -d '{"name": "app-prod-db"}'
```

**List all databases**:

```bash
curl http://localhost:8000/databases
```

**Expected**:

```json
{
  "databases": [
    {"name": "my-first-db", "state": "running", ...},
    {"name": "app-dev-db", "state": "running", ...},
    {"name": "app-staging-db", "state": "running", ...},
    {"name": "app-prod-db", "state": "running", ...}
  ],
  "total": 4
}
```

---

## Step 7: Handle Errors

### Duplicate Database Name

```bash
curl -X POST http://localhost:8000/databases \
  -H "Content-Type: application/json" \
  -d '{"name": "my-first-db"}'
```

**Response** (409 Conflict):

```json
{
  "error": "DuplicateDatabaseName",
  "message": "A database with the name 'my-first-db' already exists",
  "details": "Database names must be unique. Choose a different name."
}
```

### Invalid Database Name

```bash
curl -X POST http://localhost:8000/databases \
  -H "Content-Type: application/json" \
  -d '{"name": "my_db!"}'
```

**Response** (400 Bad Request):

```json
{
  "error": "InvalidDatabaseName",
  "message": "Database name must be 3-63 characters, alphanumeric with hyphens and underscores only",
  "details": "Name 'my_db!' contains invalid character '!'"
}
```

### Database Not Found

```bash
curl http://localhost:8000/databases/nonexistent-db
```

**Response** (404 Not Found):

```json
{
  "error": "DatabaseNotFound",
  "message": "Database 'nonexistent-db' does not exist",
  "details": null
}
```

---

## Step 8: Inspect Kubernetes Resources

See what's happening under the hood in Kubernetes.

**List StatefulSets**:

```bash
kubectl get statefulsets -n postgres

# Output:
# NAME                    READY   AGE
# postgres-my-first-db    1/1     5m
# postgres-app-dev-db     1/1     2m
# ...
```

**Inspect a StatefulSet**:

```bash
kubectl describe statefulset postgres-my-first-db -n postgres
```

**View database credentials** (stored as Kubernetes Secret):

```bash
kubectl get secret postgres-my-first-db-credentials -n postgres -o yaml

# Decode username
kubectl get secret postgres-my-first-db-credentials -n postgres -o jsonpath='{.data.username}' | base64 -d

# Decode password
kubectl get secret postgres-my-first-db-credentials -n postgres -o jsonpath='{.data.password}' | base64 -d
```

**Check PersistentVolumeClaims**:

```bash
kubectl get pvc -n postgres

# Output:
# NAME                               STATUS   VOLUME                                     CAPACITY
# postgres-data-postgres-my-first-db-0   Bound    pvc-a1b2c3d4-...                       10Gi
```

---

## Database Lifecycle States

Understanding the state machine:

```
[Create Request]
    ↓
provisioning (API creating Kubernetes resources)
    ↓
running (StatefulSet ready, health check passed)
    ↓
error (timeout, K8s error, or health check failed)
```

**Provisioning**: Resources are being created, PostgreSQL is starting up
**Running**: Database is fully operational and healthy
**Error**: Something went wrong (check `error_message` in status response)
**Stopped**: Future feature (not in MVP)

---

## Performance Expectations

Based on success criteria (SC-001 through SC-007):

- **Provisioning time**: < 60 seconds
- **Status query response**: < 500 milliseconds
- **Success rate**: 95% without manual intervention
- **Concurrency**: Handles concurrent requests without race conditions

---

## Next Steps

**Learning Path**:

1. Explore the data model (`data-model.md`) to understand schemas
2. Read API contracts (`contracts/openapi.yaml`) for full endpoint documentation
3. Review research decisions (`research.md`) to learn about technology choices
4. Examine the implementation plan (`plan.md`) for project structure

**Implementation**:

1. Run `/speckit.tasks` to generate task breakdown
2. Follow TDD: write tests first, then implement
3. Start with P1 user story (Create Database) for MVP

**Advanced Topics** (future features):

- Database deletion and cleanup
- Custom resource limits (CPU, memory, storage size)
- High availability (read replicas, failover)
- Backup and restore
- Monitoring and alerting integration
- Authentication and authorization for API access

---

## Troubleshooting

### Database stuck in "provisioning" state

```bash
# Check StatefulSet status
kubectl describe statefulset postgres-<dbname> -n postgres

# Check pod logs
kubectl logs -n postgres postgres-<dbname>-0

# Common issues:
# - Insufficient storage quota
# - Image pull errors
# - Resource limits exceeded
```

### Health check failing

```bash
# Test connection manually
kubectl exec -it -n postgres postgres-<dbname>-0 -- psql -U <username> -d postgres

# Check PostgreSQL logs
kubectl logs -n postgres postgres-<dbname>-0
```

### API service unreachable

```bash
# Check API pod status
kubectl get pods -n default

# Check logs
kubectl logs -n default deployment/pgaas-api

# Verify port-forward
kubectl port-forward -n default svc/pgaas-api 8000:8000
```

---

## Summary

You've learned how to:

✅ Deploy the PGaaS API service
✅ Create PostgreSQL databases with auto-generated credentials
✅ Connect to provisioned databases
✅ Check database status and health
✅ List all managed databases
✅ Handle common errors
✅ Inspect underlying Kubernetes resources

**Key Takeaways**:

- Database provisioning is fully automated (no manual kubectl commands)
- All infrastructure is managed as code (StatefulSets, Services, Secrets)
- API follows cloud-native patterns (stateless, externalized config, health checks)
- TDD ensures reliability (tests written before implementation)

For more details, see the implementation plan and proceed with task generation.
