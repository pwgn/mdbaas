# PGaaS - PostgreSQL Database-as-a-Service Platform

A learning-oriented, on-premise Database-as-a-Service platform for provisioning PostgreSQL instances on Kubernetes. Built with Domain-Driven Design (DDD), Test-Driven Development (TDD), and Infrastructure as Code (IaC) principles.

## Overview

PGaaS provides an API-driven interface for platform operators to create, manage, and monitor PostgreSQL database instances within a Kubernetes cluster. This project serves as a practical learning environment for building production-grade database platforms.

**Key Features:**
- **On-Demand Provisioning**: Create PostgreSQL instances via REST API
- **Automatic Credential Management**: Auto-generated secure credentials for each database
- **Health Monitoring**: Real-time status and health checks for database instances
- **Cloud-Native Architecture**: Stateless API service, horizontally scalable
- **Infrastructure as Code**: All Kubernetes resources versioned in Git

## Architecture

PGaaS follows Domain-Driven Design with a strict layered architecture:

```
┌─────────────────────────────────────────────────────────┐
│         Presentation Layer (REST API, CLI)             │
│              src/presentation/                          │
│  • FastAPI endpoints                                    │
│  • Request/Response DTOs                                │
│  • Dependency injection                                 │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│      Infrastructure Layer (Technical Concerns)          │
│          src/infrastructure/                            │
│  • PostgreSQL Repository (SQLAlchemy)                   │
│  • Kubernetes Client (kubernetes-asyncio)               │
│  • Secret/ConfigMap Management                          │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│    Application Layer (Use Case Orchestration)           │
│          src/application/                               │
│  • Provision Database Service                           │
│  • Get Status Service                                   │
│  • List Databases Service                               │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│      Domain Layer (Pure Business Logic)                 │
│            src/domain/                                  │
│  • DatabaseInstance Aggregate Root                      │
│  • Value Objects (DatabaseName, State, Credentials)     │
│  • Domain Events (Provisioned, Failed, HealthChanged)   │
│  • Repository Interfaces (NO implementation)            │
└─────────────────────────────────────────────────────────┘
```

**Dependency Rule**: Outer layers depend on inner layers. Domain layer has ZERO dependencies on infrastructure.

### Bounded Context: Database Provisioning

This system operates within the "Database Provisioning" bounded context, responsible for the lifecycle management of PostgreSQL instances. See [docs/ubiquitous-language.md](docs/ubiquitous-language.md) for domain terminology.

**Core Aggregate**: `DatabaseInstance`
- Enforces name uniqueness across all instances
- Validates state transitions (Provisioning → Running → Error)
- Generates credentials exactly once during provisioning
- Maintains health status for operational instances

## Getting Started

### Prerequisites

- **Python 3.11+**: Required for modern async features
- **uv**: Fast Rust-based package manager (replaces pip/virtualenv)
- **Kubernetes 1.28+**: Local cluster (kind/minikube) or remote cluster
- **kubectl**: Kubernetes CLI tool

### Install uv

```bash
# Linux/macOS
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or with pip
pip install uv

# Verify installation
uv --version
```

**Why uv?** uv is 10-100x faster than pip/poetry, written in Rust. It automatically manages virtual environments and uses standard `pyproject.toml` format.

### Installation

```bash
# Clone repository
git clone <repository-url>
cd DBaaS/pgaas

# Install dependencies (uv creates .venv automatically)
uv sync

# Verify installation
uv run python --version  # Should show Python 3.11+
```

### Running Tests

```bash
# Run all tests
uv run pytest

# Run specific test categories
uv run pytest -m domain        # Domain model tests
uv run pytest -m contract      # API contract tests
uv run pytest -m integration   # Integration tests (requires K8s)

# Run with coverage
uv run pytest --cov=src --cov-report=html
open htmlcov/index.html  # View coverage report
```

### Running the API Service

```bash
# Development mode (auto-reload enabled)
uv run uvicorn src.presentation.api.main:app --reload --host 0.0.0.0 --port 8000

# Production mode
uv run uvicorn src.presentation.api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

Access API documentation at:
- **OpenAPI/Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

### Quick Example

```bash
# Create a new database instance
curl -X POST http://localhost:8000/databases \
  -H "Content-Type: application/json" \
  -d '{"name": "my-app-db"}'

# Response includes connection credentials:
# {
#   "database_id": "uuid-here",
#   "name": "my-app-db",
#   "state": "running",
#   "connection_info": {
#     "host": "my-app-db.default.svc.cluster.local",
#     "port": 5432,
#     "database": "my-app-db",
#     "username": "auto-generated-user",
#     "password": "auto-generated-password"
#   }
# }

# Check database status
curl http://localhost:8000/databases/my-app-db

# List all databases
curl http://localhost:8000/databases
```

For detailed tutorial, see [../specs/001-db-provisioning-api/quickstart.md](../specs/001-db-provisioning-api/quickstart.md)

## Project Structure

```
pgaas/
├── src/
│   ├── domain/              # Domain Layer (pure business logic)
│   │   ├── model/           # Entities, Value Objects, Aggregates
│   │   ├── events/          # Domain Events
│   │   ├── services/        # Domain Services
│   │   └── repositories/    # Repository interfaces (NO implementation)
│   ├── application/         # Application Layer (use cases)
│   │   └── services/        # Application Services
│   ├── infrastructure/      # Infrastructure Layer (technical concerns)
│   │   ├── persistence/     # SQLAlchemy repositories, ORM models
│   │   └── kubernetes/      # Kubernetes client, resource managers
│   ├── presentation/        # Presentation Layer (API/CLI)
│   │   └── api/             # FastAPI routes, schemas, dependencies
│   └── config/              # Configuration management
├── tests/
│   ├── domain/              # Domain model tests (business rules)
│   ├── application/         # Application service tests
│   ├── contract/            # API contract tests (OpenAPI validation)
│   ├── integration/         # Integration tests (K8s/DB)
│   └── unit/                # Unit tests (infrastructure components)
├── k8s/                     # Kubernetes manifests (IaC)
│   ├── api-service/         # API deployment, service, configmap
│   └── database-templates/  # PostgreSQL instance templates
├── docs/                    # Documentation
│   ├── ubiquitous-language.md    # Domain glossary
│   └── architecture/        # ADRs, bounded context map
├── pyproject.toml           # Python dependencies (managed by uv)
└── pytest.ini               # Pytest configuration
```

## Development Workflow

This project follows strict TDD (Test-Driven Development) per our constitution:

1. **RED**: Write test first (it will fail)
2. **GREEN**: Implement minimum code to pass test
3. **REFACTOR**: Clean up code while keeping tests green
4. **COMMIT**: Commit working code with passing tests

```bash
# Example TDD workflow
uv run pytest tests/domain/test_database_instance.py -x  # Fails (RED)
# ... implement src/domain/model/database_instance.py ...
uv run pytest tests/domain/test_database_instance.py -x  # Passes (GREEN)
# ... refactor code ...
uv run pytest tests/domain/test_database_instance.py    # Still passes (REFACTOR)
git add . && git commit -m "Add DatabaseInstance aggregate root"
```

## Configuration

Configuration via environment variables (12-factor app):

```bash
# Database connection (for metadata persistence)
DATABASE_URL=postgresql://user:pass@localhost:5432/pgaas_metadata

# Kubernetes configuration
KUBECONFIG=/path/to/kubeconfig
KUBERNETES_NAMESPACE=default

# API configuration
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4

# Provisioning configuration
DATABASE_PROVISIONING_TIMEOUT=60  # seconds per Constitution SC-001
DATABASE_IMAGE=postgres:15
DATABASE_STORAGE_CLASS=standard
```

## Learning Resources

- **Quickstart Tutorial**: [../specs/001-db-provisioning-api/quickstart.md](../specs/001-db-provisioning-api/quickstart.md)
- **Domain Model**: [../specs/001-db-provisioning-api/data-model.md](../specs/001-db-provisioning-api/data-model.md)
- **API Contract**: [../specs/001-db-provisioning-api/contracts/openapi.yaml](../specs/001-db-provisioning-api/contracts/openapi.yaml)
- **Research Decisions**: [../specs/001-db-provisioning-api/research.md](../specs/001-db-provisioning-api/research.md)
- **Constitution**: [.specify/memory/constitution.md](.specify/memory/constitution.md)

## Constitutional Principles

This project adheres to 7 core principles:

1. **Test-First Development (NON-NEGOTIABLE)**: Tests MUST be written before implementation code
2. **Infrastructure as Code (IaC)**: All infrastructure defined, versioned, deployed via code
3. **API-First Design**: OpenAPI specifications written before implementation
4. **Cloud-Native Architecture**: Stateless services, horizontal scaling, health endpoints
5. **AI-Assisted Engineering**: AI assists with research, planning, implementation
6. **Learning-Oriented Documentation**: Documentation teaches, not just describes
7. **Domain-Driven Design (DDD)**: Domain logic isolated from infrastructure, tactical patterns enforced

See [.specify/memory/constitution.md](.specify/memory/constitution.md) for detailed principles.

## Contributing

1. All changes follow TDD workflow (tests first)
2. Domain model must remain pure (no infrastructure dependencies)
3. Respect aggregate boundaries (no direct references across aggregates)
4. Update ubiquitous language glossary when adding domain concepts
5. Infrastructure changes defined as code (no manual kubectl)

## License

[Specify your license here]

## Contact

[Specify contact information or contribution guidelines]
