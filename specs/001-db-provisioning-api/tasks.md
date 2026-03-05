# Tasks: Database Provisioning API

**Input**: Design documents from `/specs/001-db-provisioning-api/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/openapi.yaml

**Package Manager**: uv (fast Rust-based package manager)
**Tests**: MANDATORY per Constitution Principle I (Test-First Development)

**Organization**: Tasks are grouped by user story and DDD layers to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization with uv and basic structure

- [X] T001 Create project directory structure in pgaas/: src/domain/, src/application/, src/infrastructure/, src/presentation/, src/config/, tests/domain/, tests/application/, tests/contract/, tests/integration/, tests/unit/, docs/, k8s/
- [X] T002 Initialize Python project with uv: run `uv init --name pgaas --python 3.11` in pgaas/ directory
- [X] T003 Add production dependencies: `uv add fastapi uvicorn[standard] kubernetes-asyncio psycopg2-binary pydantic pydantic-settings sqlalchemy alembic bcrypt pyyaml python-multipart`
- [X] T004 Add development dependencies: `uv add --dev pytest pytest-asyncio pytest-cov httpx`
- [X] T005 [P] Create pytest.ini configuration for asyncio mode and test markers in pgaas/pytest.ini
- [X] T006 [P] Create .gitignore for Python project in pgaas/.gitignore (include .venv/, __pycache__/, .pytest_cache/, *.pyc, .coverage, htmlcov/)
- [X] T007 [P] Create README.md with project overview, uv installation guide, and DDD architecture diagram in pgaas/README.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core DDD infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Domain Layer Setup (Pure Business Logic)

- [X] T008 Create ubiquitous language glossary in docs/ubiquitous-language.md with 7 core domain terms from spec.md
- [X] T009 [P] Create base Entity class with identity equality in src/domain/model/base.py
- [X] T010 [P] Create base ValueObject class with value equality in src/domain/model/base.py
- [X] T011 [P] Create base DomainEvent class in src/domain/events/base.py
- [X] T012 Define IDatabaseInstanceRepository interface in src/domain/repositories/database_instance_repository.py with methods: find_by_id, find_by_name, find_all, save, exists_by_name

### Application Layer Setup (Use Case Orchestration)

- [X] T013 [P] Create application service base structure in src/application/services/__init__.py
- [X] T014 [P] Setup dependency injection helpers in src/config/dependencies.py

### Infrastructure Layer Setup (Technical Concerns)

- [X] T015 Setup database configuration using pydantic BaseSettings in src/config/settings.py
- [X] T016 [P] Create database session factory with SQLAlchemy async engine in src/infrastructure/persistence/database.py
- [X] T017 [P] Create SQLAlchemy Base and configure metadata in src/infrastructure/persistence/models.py
- [X] T018 [P] Initialize Alembic for migrations: run `uv run alembic init alembic` in pgaas/
- [X] T019 [P] Configure Kubernetes client factory with kubernetes_asyncio in src/infrastructure/kubernetes/k8s_client.py

### Presentation Layer Setup (API Structure)

- [X] T020 Create FastAPI app instance with metadata, CORS, and OpenAPI config in src/presentation/api/main.py
- [X] T021 [P] Implement health check endpoints (GET /health, GET /ready) in src/presentation/api/routes/health.py
- [X] T022 [P] Write contract test for health endpoints validating OpenAPI spec in tests/contract/test_health_contract.py
- [X] T023 Register health routes with FastAPI app in src/presentation/api/main.py

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Create New Database Instance (Priority: P1) 🎯 MVP

**Goal**: Enable platform operators to provision PostgreSQL databases with auto-generated credentials

**Independent Test**: Make API POST /databases request, verify database created in K8s, connect with returned credentials

### Tests for User Story 1 (TDD - WRITE FIRST) ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T024 [P] [US1] Write domain model test for DatabaseInstance aggregate invariants in tests/domain/test_database_instance.py (name uniqueness, state transitions, credential generation)
- [X] T025 [P] [US1] Write domain model test for DatabaseName value object validation in tests/domain/test_value_objects.py (3-63 chars, alphanumeric + hyphens + underscores)
- [X] T026 [P] [US1] Write domain model test for DatabaseState value object transitions in tests/domain/test_value_objects.py
- [X] T027 [P] [US1] Write domain service test for credential generation in tests/domain/test_credential_generator.py
- [X] T028 [P] [US1] Write application service test for provision database use case in tests/application/test_provision_database_service.py
- [X] T029 [P] [US1] Write contract test for POST /databases endpoint validating OpenAPI compliance in tests/contract/test_database_create_contract.py
- [X] T030 [P] [US1] Write integration test for full provisioning flow (API → K8s → health check) in tests/integration/test_provisioning_flow.py

### Implementation for User Story 1 (DDD Layers)

**Domain Layer (Pure Business Logic):**

- [X] T031 [P] [US1] Create DatabaseName value object with validation in src/domain/model/value_objects.py
- [X] T032 [P] [US1] Create DatabaseState value object (enum: Provisioning, Running, Error, Stopped) in src/domain/model/value_objects.py
- [X] T033 [P] [US1] Create DatabaseCredentials value object (immutable username/password pair) in src/domain/model/value_objects.py
- [X] T034 [P] [US1] Create ConnectionInfo value object (host, port, database name) in src/domain/model/value_objects.py
- [X] T035 [P] [US1] Create HealthStatus value object (healthy/unhealthy with timestamp) in src/domain/model/value_objects.py
- [X] T036 [US1] Create DatabaseInstance aggregate root with invariants in src/domain/model/database_instance.py (enforces name uniqueness, state transitions, credential generation rules)
- [X] T037 [P] [US1] Define DatabaseInstanceProvisioningStarted event in src/domain/events/database_events.py
- [X] T038 [P] [US1] Define DatabaseInstanceProvisioned event in src/domain/events/database_events.py
- [X] T039 [P] [US1] Define DatabaseInstanceProvisioningFailed event in src/domain/events/database_events.py
- [X] T040 [US1] Implement CredentialGeneratorService domain service in src/domain/services/credential_generator.py using secrets module

**Application Layer (Use Case Orchestration):**

- [X] T041 [US1] Implement ProvisionDatabaseService application service in src/application/services/provision_database_service.py (orchestrates: validate name, check duplicates via repository, generate credentials via domain service, create K8s resources via infrastructure, wait for ready, update aggregate state, persist via repository)
- [X] T042 [US1] Add validation and error handling in application layer for invalid names and duplicate detection

**Infrastructure Layer (Technical Concerns):**

- [X] T043 [P] [US1] Create DatabaseInstanceORM model with SQLAlchemy in src/infrastructure/persistence/models.py (separate from domain model, maps to database_instances table)
- [X] T044 [US1] Implement DatabaseInstanceRepository using SQLAlchemy in src/infrastructure/persistence/database_instance_repository.py (maps between domain DatabaseInstance and ORM model)
- [X] T045 [US1] Create Alembic migration for database_instances table: run `uv run alembic revision --autogenerate -m "Add database_instances table"`
- [X] T046 [P] [US1] Implement StatefulSetManager in src/infrastructure/kubernetes/statefulset_manager.py with create_statefulset method
- [X] T047 [P] [US1] Implement ServiceManager in src/infrastructure/kubernetes/service_manager.py with create_service method (headless service)
- [X] T048 [P] [US1] Implement SecretManager in src/infrastructure/kubernetes/secret_manager.py with create_secret method for credentials
- [X] T049 [US1] Implement wait_for_ready method in src/infrastructure/kubernetes/statefulset_manager.py with 60-second timeout (per SC-001)
- [X] T050 [US1] Implement health check function using psycopg2 in src/infrastructure/persistence/health_checker.py (TCP + SELECT 1 query)

**Presentation Layer (API Endpoints):**

- [X] T051 [P] [US1] Create CreateDatabaseRequest DTO schema with validation in src/presentation/api/schemas/database_schemas.py
- [X] T052 [P] [US1] Create CreateDatabaseResponse DTO schema in src/presentation/api/schemas/database_schemas.py
- [X] T053 [P] [US1] Create ConnectionInfo DTO schema in src/presentation/api/schemas/database_schemas.py
- [X] T054 [P] [US1] Create ErrorResponse DTO schema in src/presentation/api/schemas/database_schemas.py
- [X] T055 [US1] Implement POST /databases route handler in src/presentation/api/routes/databases.py (maps DTO → application service → DTO)
- [X] T056 [US1] Register database routes with FastAPI app in src/presentation/api/main.py
- [X] T057 [US1] Add structured logging for provisioning operations in src/application/services/provision_database_service.py

**Checkpoint**: At this point, User Story 1 (create database) should be fully functional and testable independently. This is the MVP!

---

## Phase 4: User Story 2 - Check Database Status (Priority: P2)

**Goal**: Enable platform operators to query status and health of provisioned databases

**Independent Test**: Create database via US1, then query GET /databases/{name} to receive status and health information

### Tests for User Story 2 (TDD - WRITE FIRST) ⚠️

- [X] T058 [P] [US2] Write application service test for get database status use case in tests/application/test_get_database_status_service.py
- [X] T059 [P] [US2] Write contract test for GET /databases/{name} endpoint validating OpenAPI compliance in tests/contract/test_database_status_contract.py
- [X] T060 [P] [US2] Write integration test for status query of running database in tests/integration/test_database_status.py
- [X] T061 [P] [US2] Write integration test for status query of non-existent database (404 error) in tests/integration/test_database_status.py

### Implementation for User Story 2 (DDD Layers)

**Domain Layer:**

- [X] T062 [P] [US2] Add updateHealthStatus method to DatabaseInstance aggregate in src/domain/model/database_instance.py
- [X] T063 [P] [US2] Define DatabaseInstanceHealthStatusChanged event in src/domain/events/database_events.py

**Application Layer:**

- [X] T064 [US2] Implement GetDatabaseStatusService application service in src/application/services/get_database_status_service.py (fetches via repository, runs health check via infrastructure, updates health status on aggregate, persists, returns status)
- [X] T065 [US2] Add error handling for database not found (404) in application layer

**Infrastructure Layer:**

- [X] T066 [US2] Add find_by_name method implementation to DatabaseInstanceRepository in src/infrastructure/persistence/database_instance_repository.py

**Presentation Layer:**

- [X] T067 [P] [US2] Create DatabaseStatusResponse DTO schema per data-model.md in src/presentation/api/schemas/database_schemas.py
- [X] T068 [US2] Implement GET /databases/{name} route handler in src/presentation/api/routes/databases.py
- [X] T069 [US2] Add logging for status queries in src/application/services/get_database_status_service.py

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - List All Database Instances (Priority: P3)

**Goal**: Enable platform operators to view all provisioned databases for management and audit

**Independent Test**: Create multiple databases via US1, then query GET /databases to receive list of all instances

### Tests for User Story 3 (TDD - WRITE FIRST) ⚠️

- [ ] T070 [P] [US3] Write application service test for list databases use case in tests/application/test_list_databases_service.py
- [ ] T071 [P] [US3] Write contract test for GET /databases endpoint validating OpenAPI compliance in tests/contract/test_database_list_contract.py
- [ ] T072 [P] [US3] Write integration test for listing multiple databases in tests/integration/test_database_list.py
- [ ] T073 [P] [US3] Write integration test for listing when no databases exist (empty list) in tests/integration/test_database_list.py

### Implementation for User Story 3 (DDD Layers)

**Domain Layer:**

- [ ] T074 No new domain model changes needed for US3 (uses existing DatabaseInstance aggregate)

**Application Layer:**

- [ ] T075 [US3] Implement ListDatabasesService application service in src/application/services/list_databases_service.py (queries all via repository, returns summary list)

**Infrastructure Layer:**

- [ ] T076 [US3] Add find_all method implementation to DatabaseInstanceRepository in src/infrastructure/persistence/database_instance_repository.py

**Presentation Layer:**

- [ ] T077 [P] [US3] Create DatabaseListResponse DTO schema per data-model.md in src/presentation/api/schemas/database_schemas.py
- [ ] T078 [P] [US3] Create DatabaseSummary DTO schema in src/presentation/api/schemas/database_schemas.py
- [ ] T079 [US3] Implement GET /databases route handler in src/presentation/api/routes/databases.py
- [ ] T080 [US3] Add logging for list operations in src/application/services/list_databases_service.py

**Checkpoint**: All user stories should now be independently functional

---

## Phase 6: Local E2E Validation (Real Infrastructure)

**Purpose**: Verify the entire system works against a real Kubernetes cluster and PostgreSQL instance — not mocks. This phase should have been done incrementally alongside each user story. It uncovers bugs in infrastructure adapters (K8s managers, health checker) that mocked tests cannot catch.

**⚠️ CRITICAL**: Run this before Phase 7 (K8s manifests). Bugs found here will affect the K8s deployment manifests.

### Environment Bootstrap

- [X] TE01 Create RBAC ClusterRole and ClusterRoleBinding for API to manage StatefulSets/Services/Secrets/PVCs in postgres namespace in k8s/rbac/rbac.yaml
- [X] TE02 Create `.env.example` documenting all required environment variables with defaults and descriptions in pgaas/.env.example
- [X] TE03 Verify `uv run alembic upgrade head` runs cleanly against a real PostgreSQL instance (docker run postgres:15)
- [X] TE04 Verify API starts and `/health` responds: `uv run uvicorn src.presentation.api.main:app --reload` + `curl http://localhost:8000/health`

### Real Smoke Tests (per user story)

- [X] TE05 [US1] Real smoke test: POST /databases against kind cluster, verify StatefulSet + Service + Secret appear via `kubectl get all -n postgres`
- [X] TE06 [US2] Real smoke test: GET /databases/{name} returns live health status after TE05 (real psycopg2 health check)
- [X] TE07 [US3] Real smoke test: GET /databases returns list with the database created in TE05

**Checkpoint**: API communicates with a real Kubernetes cluster and real PostgreSQL. All three user stories verified against live infrastructure.

---

## Phase 7: Infrastructure as Code (Kubernetes Manifests)

**Purpose**: Create Kubernetes deployment manifests per Constitution Principle II (IaC)

- [ ] T081 [P] Create API service Deployment manifest with environment variable configuration in k8s/api-service/deployment.yaml
- [ ] T082 [P] Create API service Service manifest (LoadBalancer or ClusterIP) in k8s/api-service/service.yaml
- [ ] T083 [P] Create API service ConfigMap for non-sensitive configuration in k8s/api-service/configmap.yaml
- [ ] T084 [P] Create StatefulSet template for PostgreSQL instances in k8s/database-templates/statefulset-template.yaml
- [ ] T085 [P] Create Service template (headless) for PostgreSQL instances in k8s/database-templates/service-template.yaml
- [ ] T086 [P] Create PVC template for PostgreSQL data volumes in k8s/database-templates/pvc-template.yaml

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T087 [P] Add comprehensive input validation for all API endpoints with clear error messages per FR-010 across src/presentation/api/routes/
- [ ] T088 [P] Add comprehensive error handling and logging for K8s API errors in src/infrastructure/kubernetes/*
- [ ] T089 [P] Add timeout handling for provisioning operations (60s per SC-001) in src/application/services/provision_database_service.py
- [ ] T090 [P] Add concurrency protection for duplicate name checks using database transactions in src/infrastructure/persistence/database_instance_repository.py
- [ ] T091 Create Dockerfile with multi-stage build using uv for fast, reproducible builds in pgaas/Dockerfile
- [ ] T092 Export OpenAPI spec from FastAPI app to contracts/openapi.yaml and verify it matches design
- [ ] T093 Create bounded context map documenting domain boundaries in docs/architecture/bounded-context-map.md
- [ ] T094 Update README.md with deployment instructions, uv usage examples, and DDD architecture explanation in pgaas/README.md
- [ ] T095 Run full test suite and validate all tests pass: `uv run pytest -v --cov=src --cov-report=html` in pgaas/
- [ ] T096 Validate quickstart.md examples work end-to-end following tutorial steps

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-5)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P3)
- **Local E2E Validation (Phase 6)**: Depends on all user stories being complete — validates real infrastructure before investing in deployment manifests
- **Infrastructure (Phase 7)**: Depends on Phase 6 passing — manifests are informed by what actually works
- **Polish (Phase 8)**: Depends on all desired user stories and Phase 6 being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Independent of US1 implementation (but needs database to query for testing)
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Independent of US1/US2 implementation (but needs databases to list for testing)

### Within Each User Story (DDD Layer Dependencies)

- **Tests** MUST be written and FAIL before implementation (TDD Red phase)
- **Domain Layer** → **Application Layer** → **Infrastructure Layer** → **Presentation Layer**
- Domain layer has NO dependencies on other layers (pure business logic)
- Application layer depends on domain interfaces
- Infrastructure layer implements domain repository interfaces
- Presentation layer depends on application services

### Parallel Opportunities

- **Setup tasks** (T005, T006, T007): All can run in parallel
- **Foundational domain layer** (T009, T010, T011): All can run in parallel
- **Foundational infrastructure layer** (T016, T017, T019): Can run in parallel
- **User Story 1 tests** (T024-T030): All can run in parallel
- **User Story 1 value objects** (T031-T035): All can run in parallel
- **User Story 1 domain events** (T037, T038, T039): All can run in parallel
- **User Story 1 infrastructure managers** (T046, T047, T048): All can run in parallel
- **User Story 1 DTOs** (T051, T052, T053, T054): All can run in parallel
- **User Story 2 tests** (T058-T061): All can run in parallel
- **User Story 3 tests** (T070-T073): All can run in parallel
- **Infrastructure manifests** (T081-T086): All can run in parallel
- **Polish tasks** (T087-T090): All can run in parallel

---

## Parallel Example: User Story 1 (Domain Layer)

```bash
# Launch all tests for User Story 1 together (TDD Red phase):
Task T024: "Domain model test for DatabaseInstance aggregate invariants"
Task T025: "Domain model test for DatabaseName value object validation"
Task T026: "Domain model test for DatabaseState value object transitions"
Task T027: "Domain service test for credential generation"
Task T028: "Application service test for provision database use case"
Task T029: "Contract test for POST /databases endpoint"
Task T030: "Integration test for full provisioning flow"

# After tests fail, launch all Value Objects together (TDD Green phase):
Task T031: "Create DatabaseName value object"
Task T032: "Create DatabaseState value object"
Task T033: "Create DatabaseCredentials value object"
Task T034: "Create ConnectionInfo value object"
Task T035: "Create HealthStatus value object"

# Launch all Domain Events together:
Task T037: "Define DatabaseInstanceProvisioningStarted event"
Task T038: "Define DatabaseInstanceProvisioned event"
Task T039: "Define DatabaseInstanceProvisioningFailed event"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (initialize project with uv)
2. Complete Phase 2: Foundational (DDD layers foundation - CRITICAL)
3. Complete Phase 3: User Story 1
   - Write ALL tests first (T024-T030) - FAIL
   - Implement domain layer (T031-T040) - tests START PASSING
   - Implement application layer (T041-T042)
   - Implement infrastructure layer (T043-T050)
   - Implement presentation layer (T051-T057) - ALL TESTS PASS
4. **STOP and VALIDATE**: Test User Story 1 independently using quickstart.md
5. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Deploy/Demo
4. Add User Story 3 → Test independently → Deploy/Demo
5. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1 (create database)
   - Developer B: User Story 2 (status query)
   - Developer C: User Story 3 (list databases)
   - Developer D: Infrastructure manifests (Phase 6)
3. Stories complete and integrate independently

---

## TDD Workflow Example (User Story 1)

Following Constitution Principle I (Test-First Development):

1. **RED**: Write tests T024-T030 (all FAIL - no implementation exists)
2. **Get approval**: User/team reviews tests, confirms they capture requirements
3. **Verify failure**: Run `uv run pytest`, confirm all new tests fail as expected
4. **GREEN**: Implement domain layer (T031-T040), application layer (T041-T042), infrastructure layer (T043-T050), presentation layer (T051-T057) until all tests pass
5. **REFACTOR**: Clean up code, improve structure, tests still pass
6. **Commit**: Commit working code with passing tests

**Repeat for each user story**

---

## uv Command Reference

Quick reference for Python package management with uv throughout implementation:

```bash
# Project initialization
uv init --name pgaas --python 3.11    # Initialize project with Python 3.11+
uv sync                                # Install all dependencies from pyproject.toml

# Dependency management
uv add <package>                       # Add production dependency
uv add --dev <package>                 # Add development dependency
uv remove <package>                    # Remove dependency
uv lock                                # Update lock file

# Running commands (uv manages virtual environment automatically)
uv run uvicorn src.presentation.api.main:app --reload --host 0.0.0.0 --port 8000
uv run pytest                          # Run all tests
uv run pytest -v                       # Verbose test output
uv run pytest tests/integration        # Run specific test directory
uv run pytest --cov=src --cov-report=html  # Run tests with coverage
uv run alembic upgrade head            # Run database migrations
uv run python scripts/export_openapi.py  # Run custom scripts

# Development workflow (TDD)
uv run pytest -x                       # Stop on first test failure (useful for TDD)
uv run pytest -k "test_create"         # Run tests matching pattern
uv run pytest --lf                     # Run last failed tests
uv run pytest --tb=short               # Shorter traceback format
uv run pytest tests/domain             # Run domain layer tests only
```

**Why uv?**
- 10-100x faster than pip/poetry (Rust-based)
- Automatic virtual environment management (no manual venv needed)
- Built-in lock file support (uv.lock) for reproducible builds
- Uses standard pyproject.toml format
- Single tool replaces pip, pip-tools, virtualenv, and more

---

## Notes

- **Package Manager**: Use uv for ALL Python package management (no pip/poetry)
- **DDD Enforcement**: Domain layer tasks MUST NOT depend on infrastructure; use dependency inversion
- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- **TDD Required**: Tests MUST be written first per Constitution Principle I (NON-NEGOTIABLE)
- Verify tests fail before implementing: `uv run pytest`
- Domain layer is pure (no SQLAlchemy, no Kubernetes, no FastAPI)
- Application layer orchestrates (thin layer delegating to domain)
- Infrastructure layer implements repository interfaces defined in domain
- Presentation layer maps DTOs ↔ application services
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- All tasks follow strict checklist format: `- [ ] TID [P?] [Story?] Description with file path`
