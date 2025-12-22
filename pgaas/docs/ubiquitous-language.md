# Ubiquitous Language: Database Provisioning

**Bounded Context**: Database Provisioning
**Last Updated**: 2025-12-22

This document defines the ubiquitous language used within the Database Provisioning bounded context. All team members (developers, operators, stakeholders) use these terms consistently in conversation, documentation, and code.

---

## Core Domain Terms

### Database Instance

A provisioned PostgreSQL database with unique identity, managed lifecycle, and isolated resources.

**Key Characteristics**:
- Has a unique Database Name (identifier)
- Exists in exactly one Database State at any time
- Has its own storage volume (isolated from other instances)
- Generates Credentials once during provisioning
- Provides connection information for client access
- Tracks Health Status for operational monitoring

**Lifecycle**: Created through Provisioning → Running → (optionally) Error or Stopped

**Example**: "The platform operator requested a new database instance named 'auth-service-db' for the authentication microservice."

---

### Provision

The act of creating and initializing a new Database Instance until it becomes operational.

**What Happens During Provisioning**:
1. Validate Database Name (uniqueness, format)
2. Generate Credentials (username and password)
3. Create Kubernetes resources (StatefulSet, Service, PVC)
4. Wait for PostgreSQL pod to become ready
5. Verify Health (connectivity check)
6. Transition Database Instance to Running state

**Duration**: Provisioning MUST complete within 60 seconds (per Success Criteria SC-001)

**Outcomes**:
- **Success**: Database Instance transitions to Running state, Credentials returned to operator
- **Failure**: Database Instance transitions to Error state with error message

**Example**: "Provisioning the 'payment-db' instance failed due to insufficient storage capacity."

---

### Database Name

A unique identifier for a Database Instance within the platform.

**Validation Rules**:
- Length: 3-63 characters
- Characters: Alphanumeric (a-z, A-Z, 0-9), hyphens (-), underscores (_)
- Uniqueness: No two Database Instances can share the same name
- Case-sensitive: 'MyDB' and 'mydb' are distinct names

**Technical Note**: Database Name becomes the Kubernetes resource name and DNS hostname.

**Examples**:
- ✅ Valid: `user-service-db`, `auth_db_v2`, `payments-prod`
- ❌ Invalid: `db` (too short), `my database` (spaces), `db@prod` (special char @)

---

### Database State

The lifecycle phase of a Database Instance at any given moment.

**Possible States**:

- **Provisioning**: Database Instance is being created and initialized
  - Kubernetes resources are being deployed
  - PostgreSQL is starting up
  - Health checks are pending

- **Running**: Database Instance is operational and healthy
  - PostgreSQL is accepting connections
  - Health checks are passing
  - Clients can connect using Credentials

- **Error**: Database Instance encountered a failure
  - Provisioning failed (e.g., resource exhaustion, invalid config)
  - Runtime error occurred (e.g., pod crash, disk full)
  - Error message provides diagnostic information

- **Stopped**: Database Instance is intentionally stopped (future feature)
  - Resources exist but PostgreSQL is not running
  - Can be restarted without reprovisioning

**State Transitions**:
- Provisioning → Running (successful provisioning)
- Provisioning → Error (provisioning failure)
- Running → Error (runtime failure)
- Running → Stopped (intentional shutdown, future)
- Stopped → Running (restart, future)

**Example**: "The database instance 'analytics-db' transitioned from Provisioning to Running state after 45 seconds."

---

### Credentials

Auto-generated authentication information (username and password) for accessing a Database Instance.

**Key Characteristics**:
- **Generated Once**: Created during Provisioning, never regenerated
- **Secure**: Password uses cryptographically random characters
- **Returned Once**: Provided in provisioning response; operator must store securely
- **Immutable**: Cannot be changed after generation (future: rotation feature)

**Format**:
- **Username**: Auto-generated unique identifier (e.g., `db_user_abc123`)
- **Password**: Random alphanumeric string (minimum 32 characters)

**Security**:
- Transmitted via HTTPS only
- Stored as Kubernetes Secret
- Never logged in plaintext
- Operator responsible for secure storage after retrieval

**Example**: "The Credentials for 'orders-db' were returned in the provisioning response and stored in the application's secret manager."

---

### Health Check

Verification of Database Instance connectivity and operational readiness.

**What is Checked**:
- **TCP Connectivity**: Can the PostgreSQL port be reached?
- **PostgreSQL Readiness**: Does `SELECT 1` query succeed?
- **Response Time**: Does the database respond within acceptable latency?

**Health Status Outcomes**:
- **Healthy**: All checks pass, database is operational
- **Unhealthy**: One or more checks fail, database may be unavailable

**Frequency**:
- During Provisioning: Continuous polling until healthy (or timeout at 60s)
- After Provisioning: On-demand (when status is queried via API)
- Future: Periodic background health monitoring

**Example**: "The Health Check for 'users-db' failed because the PostgreSQL pod was in CrashLoopBackOff state."

---

### Platform Operator

A user authorized to create and manage Database Instances.

**Responsibilities**:
- Request new Database Instances via API
- Monitor Database Instance status and health
- Manage Credentials securely
- Troubleshoot provisioning failures
- Audit Database Instance usage

**Authentication** (future feature):
- MVP: No authentication (trusted internal network)
- Future: API key, OAuth, or client certificate authentication

**Example**: "The platform operator provisioned three database instances for the development environment."

---

## Aggregate Boundaries

### DatabaseInstance (Aggregate Root)

**Invariants Enforced**:
1. **Name Uniqueness**: No two DatabaseInstance aggregates can have the same Database Name
2. **Valid State Transitions**: State changes follow allowed paths (e.g., cannot go Provisioning → Stopped)
3. **Credentials Generated Once**: Credentials are created during Provisioning and never regenerated
4. **Health Status Updates**: Health Status can only be updated for Running instances

**Value Objects Contained**:
- DatabaseName
- DatabaseState
- DatabaseCredentials
- ConnectionInfo
- HealthStatus

**Domain Events Published**:
- DatabaseInstanceProvisioningStarted
- DatabaseInstanceProvisioned
- DatabaseInstanceProvisioningFailed
- DatabaseInstanceHealthStatusChanged

---

## Domain Events

Domain Events signal significant state changes within the bounded context.

### DatabaseInstanceProvisioningStarted

**Triggered When**: Provisioning begins for a new Database Instance

**Carries**:
- `databaseName` (string): Name of the Database Instance being provisioned
- `requestTimestamp` (datetime): When provisioning was requested

**Use Cases**:
- Logging and audit trail
- Triggering monitoring/alerting setup

---

### DatabaseInstanceProvisioned

**Triggered When**: Database Instance successfully transitions to Running state

**Carries**:
- `databaseId` (UUID): Unique identifier for the Database Instance
- `databaseName` (string): Name of the provisioned Database Instance
- `connectionInfo` (ConnectionInfo): Host, port, database name
- `credentials` (DatabaseCredentials): Username and password
- `provisionedTimestamp` (datetime): When provisioning completed

**Use Cases**:
- Sending Credentials to operator
- Recording successful provisioning metrics
- Triggering post-provisioning workflows

---

### DatabaseInstanceProvisioningFailed

**Triggered When**: Provisioning fails and Database Instance transitions to Error state

**Carries**:
- `databaseId` (UUID): Unique identifier for the failed Database Instance
- `databaseName` (string): Name of the Database Instance
- `errorMessage` (string): Diagnostic error message
- `failureTimestamp` (datetime): When failure occurred

**Use Cases**:
- Alerting operators to failures
- Recording failure metrics
- Troubleshooting diagnostics

---

### DatabaseInstanceHealthStatusChanged

**Triggered When**: Health Check status changes (healthy ↔ unhealthy)

**Carries**:
- `databaseId` (UUID): Unique identifier for the Database Instance
- `previousStatus` (bool): Previous health status (healthy/unhealthy)
- `newStatus` (bool): New health status (healthy/unhealthy)
- `checkTimestamp` (datetime): When health check was performed

**Use Cases**:
- Alerting operators to degraded databases
- Recording uptime metrics
- Triggering automated remediation (future)

---

## Repository Contracts

### IDatabaseInstanceRepository

Interface for accessing DatabaseInstance aggregate roots (persistence abstraction).

**Operations**:

- `findById(id: UUID) -> DatabaseInstance | None`
  Retrieve Database Instance by unique identifier

- `findByName(name: DatabaseName) -> DatabaseInstance | None`
  Retrieve Database Instance by unique name

- `findAll() -> List[DatabaseInstance]`
  Retrieve all Database Instances (for listing)

- `save(databaseInstance: DatabaseInstance) -> None`
  Persist a new or updated Database Instance

- `existsByName(name: DatabaseName) -> bool`
  Check if Database Name is already in use (duplicate prevention)

**Implementation Note**: Repository implementation lives in infrastructure layer (SQLAlchemy), interface defined in domain layer.

---

## Relationships to Future Bounded Contexts

The Database Provisioning context will interact with future contexts:

- **Database Backup & Recovery**: Provisioning creates backup schedules
- **Resource Quota Management**: Provisioning checks quota limits
- **Multi-Tenancy & Access Control**: Provisioning validates tenant permissions
- **Database Migration**: Provisioning triggers schema initialization

These contexts are OUT OF SCOPE for the current MVP.

---

## Usage Guidelines

1. **Always use these terms** in code (class names, methods, variables)
2. **Always use these terms** in conversation with team members
3. **Always use these terms** in documentation and commit messages
4. **Update this glossary** when adding new domain concepts
5. **Challenge ambiguity**: If a term is unclear, clarify and update this document

---

**Glossary Version**: 1.0.0
**Maintained By**: Platform Team
**Review Frequency**: Every feature release
