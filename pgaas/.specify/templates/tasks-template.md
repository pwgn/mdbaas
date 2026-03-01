---

description: "Task list template for feature implementation"
---

# Tasks: [FEATURE NAME]

**Input**: Design documents from `/specs/[###-feature-name]/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: The examples below include test tasks. Tests are OPTIONAL - only include them if explicitly requested in the feature specification.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root
- **Web app**: `backend/src/`, `frontend/src/`
- **Mobile**: `api/src/`, `ios/src/` or `android/src/`
- Paths shown below assume single project - adjust based on plan.md structure

<!-- 
  ============================================================================
  IMPORTANT: The tasks below are SAMPLE TASKS for illustration purposes only.
  
  The /speckit.tasks command MUST replace these with actual tasks based on:
  - User stories from spec.md (with their priorities P1, P2, P3...)
  - Feature requirements from plan.md
  - Entities from data-model.md
  - Endpoints from contracts/
  
  Tasks MUST be organized by user story so each story can be:
  - Implemented independently
  - Tested independently
  - Delivered as an MVP increment
  
  DO NOT keep these sample tasks in the generated tasks.md file.
  ============================================================================
-->

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create project structure per implementation plan
- [ ] T002 Initialize [language] project with [framework] dependencies
- [ ] T003 [P] Configure linting and formatting tools

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

Examples of foundational tasks (adjust based on your project):

**Domain Layer Setup:**
- [ ] T004 Define ubiquitous language glossary in docs/ubiquitous-language.md
- [ ] T005 [P] Create base Entity class with identity in src/domain/model/base.py
- [ ] T006 [P] Create base Value Object class in src/domain/model/base.py
- [ ] T007 [P] Create domain event base class in src/domain/events/base.py
- [ ] T008 Define repository interfaces for aggregate roots in src/domain/repositories/

**Application Layer Setup:**
- [ ] T009 [P] Setup application service base structure in src/application/services/
- [ ] T010 [P] Create use case templates and dependency injection setup

**Infrastructure Layer Setup:**
- [ ] T011 Setup database schema and migrations framework in src/infrastructure/persistence/
- [ ] T012 [P] Implement repository base classes using SQLAlchemy in src/infrastructure/persistence/
- [ ] T013 [P] Configure error handling and logging infrastructure
- [ ] T014 Setup environment configuration management in src/config/

**Presentation Layer Setup:**
- [ ] T015 [P] Setup API routing structure with FastAPI in src/presentation/api/
- [ ] T016 [P] Implement authentication/authorization middleware (if needed)

**Local Environment Bootstrap** ⚠️ REQUIRED — mocked tests cannot catch infrastructure bugs:
- [ ] T017 Create `.env.example` with all required environment variables documented
- [ ] T018 Create RBAC manifests (or equivalent access control) for local dev in k8s/rbac/ (if K8s involved)
- [ ] T019 Verify migrations/schema setup runs against a real local database instance
- [ ] T020 Verify app starts and health endpoint responds against real local infrastructure

**Checkpoint**: Foundation ready AND local environment verified — user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - [Title] (Priority: P1) 🎯 MVP

**Goal**: [Brief description of what this story delivers]

**Independent Test**: [How to verify this story works on its own]

### Tests for User Story 1 (OPTIONAL - only if tests requested) ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T017 [P] [US1] Domain model tests for [Aggregate] business rules in tests/domain/test_[aggregate].py
- [ ] T018 [P] [US1] Application service tests for [UseCase] in tests/application/test_[usecase].py
- [ ] T019 [P] [US1] Contract test for [endpoint] in tests/contract/test_[name].py
- [ ] T020 [P] [US1] Integration test for [user journey] in tests/integration/test_[name].py

### Implementation for User Story 1 (DDD Layers)

**Domain Layer:**
- [ ] T021 [P] [US1] Create [ValueObject] in src/domain/model/[vo_name].py
- [ ] T022 [P] [US1] Create [Entity] in src/domain/model/[entity_name].py
- [ ] T023 [US1] Create [AggregateRoot] with invariants in src/domain/model/[aggregate_name].py
- [ ] T024 [P] [US1] Define [DomainEvent] in src/domain/events/[event_name].py
- [ ] T025 [P] [US1] Define [Repository] interface in src/domain/repositories/[repo_name].py
- [ ] T026 [US1] Implement [DomainService] if needed in src/domain/services/[service_name].py

**Application Layer:**
- [ ] T027 [US1] Implement [ApplicationService] for use case orchestration in src/application/services/[service_name].py
- [ ] T028 [US1] Add validation and error handling in application layer

**Infrastructure Layer:**
- [ ] T029 [US1] Implement [Repository] using SQLAlchemy in src/infrastructure/persistence/[repo_name].py
- [ ] T030 [P] [US1] Create ORM models (separate from domain) in src/infrastructure/persistence/models.py
- [ ] T031 [US1] Implement [ExternalService] integration (e.g., K8s) in src/infrastructure/[service_name].py

**Presentation Layer:**
- [ ] T032 [US1] Create API endpoint for [operation] in src/presentation/api/routes/[route_name].py
- [ ] T033 [US1] Add request/response DTOs (separate from domain) in src/presentation/api/schemas/
- [ ] T034 [US1] Add logging and observability for user story 1 operations

**Real Smoke Test** (non-mocked — run against local infrastructure from Phase 2 bootstrap):
- [ ] TXXX [US1] Real smoke test: exercise [primary US1 action] against local infrastructure, verify side effects (e.g. `kubectl get`, DB query, file exists)

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently — both via mocked tests AND real infrastructure

---

## Phase 4: User Story 2 - [Title] (Priority: P2)

**Goal**: [Brief description of what this story delivers]

**Independent Test**: [How to verify this story works on its own]

### Tests for User Story 2 (OPTIONAL - only if tests requested) ⚠️

- [ ] T018 [P] [US2] Contract test for [endpoint] in tests/contract/test_[name].py
- [ ] T019 [P] [US2] Integration test for [user journey] in tests/integration/test_[name].py

### Implementation for User Story 2

- [ ] T020 [P] [US2] Create [Entity] model in src/models/[entity].py
- [ ] T021 [US2] Implement [Service] in src/services/[service].py
- [ ] T022 [US2] Implement [endpoint/feature] in src/[location]/[file].py
- [ ] T023 [US2] Integrate with User Story 1 components (if needed)

**Real Smoke Test**:
- [ ] TXXX [US2] Real smoke test: exercise [primary US2 action] against local infrastructure and verify result

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently — mocked tests AND real infrastructure

---

## Phase 5: User Story 3 - [Title] (Priority: P3)

**Goal**: [Brief description of what this story delivers]

**Independent Test**: [How to verify this story works on its own]

### Tests for User Story 3 (OPTIONAL - only if tests requested) ⚠️

- [ ] T024 [P] [US3] Contract test for [endpoint] in tests/contract/test_[name].py
- [ ] T025 [P] [US3] Integration test for [user journey] in tests/integration/test_[name].py

### Implementation for User Story 3

- [ ] T026 [P] [US3] Create [Entity] model in src/models/[entity].py
- [ ] T027 [US3] Implement [Service] in src/services/[service].py
- [ ] T028 [US3] Implement [endpoint/feature] in src/[location]/[file].py

**Real Smoke Test**:
- [ ] TXXX [US3] Real smoke test: exercise [primary US3 action] against local infrastructure and verify result

**Checkpoint**: All user stories should now be independently functional — mocked tests AND real infrastructure

---

[Add more user story phases as needed, following the same pattern]

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] TXXX [P] Documentation updates in docs/
- [ ] TXXX Code cleanup and refactoring
- [ ] TXXX Performance optimization across all stories
- [ ] TXXX [P] Additional unit tests (if requested) in tests/unit/
- [ ] TXXX Security hardening
- [ ] TXXX Run quickstart.md validation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories. **Includes local environment bootstrap** — real infrastructure must be running before any user story begins
- **User Stories (Phase 3+)**: All depend on Foundational phase completion (including environment bootstrap)
  - Each story ends with a **real smoke test** against local infrastructure — mocked tests alone are insufficient
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P3)
- **Polish (Final Phase)**: Depends on all desired user stories being complete — both mocked tests and real smoke tests passing

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - May integrate with US1 but should be independently testable
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - May integrate with US1/US2 but should be independently testable

### Within Each User Story

- Tests (if included) MUST be written and FAIL before implementation
- Models before services
- Services before endpoints
- Core implementation before integration
- Story complete before moving to next priority
- **Commit after each TDD cycle** (NON-NEGOTIABLE):
  1. Write tests → verify they FAIL → **commit** (`red: add failing tests for X`)
  2. Implement until tests pass → **commit** (`green: implement X`)
  3. Refactor if needed → verify tests still pass → **commit** (`refactor: clean up X`)

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel
- All Foundational tasks marked [P] can run in parallel (within Phase 2)
- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows)
- All tests for a user story marked [P] can run in parallel
- Models within a story marked [P] can run in parallel
- Different user stories can be worked on in parallel by different team members

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together (if tests requested):
Task: "Contract test for [endpoint] in tests/contract/test_[name].py"
Task: "Integration test for [user journey] in tests/integration/test_[name].py"

# Launch all models for User Story 1 together:
Task: "Create [Entity1] model in src/models/[entity1].py"
Task: "Create [Entity2] model in src/models/[entity2].py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently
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
   - Developer A: User Story 1
   - Developer B: User Story 2
   - Developer C: User Story 3
3. Stories complete and integrate independently

---

## TDD Commit Workflow (NON-NEGOTIABLE)

Every TDD cycle MUST produce at least one commit. This is a hard requirement from the project constitution.

```
RED:      Write failing tests → run pytest (confirm FAIL) → git commit "red: ..."
GREEN:    Implement minimum code → run pytest (confirm PASS) → git commit "green: ..."
REFACTOR: Clean up code → run pytest (confirm still PASS) → git commit "refactor: ..."
```

**Why**: Small commits create a clear audit trail, make bisection easy, and enforce discipline.
**No exceptions**: Do not batch multiple TDD cycles into a single commit.

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing (TDD Red → Green → Refactor → Commit)
- **Commit after EVERY TDD cycle** — not after every task, not at end of day: after EACH cycle
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
- **DDD Enforcement**: Domain layer tasks MUST NOT depend on infrastructure; use dependency inversion
- **Skills**: Leverage specialized agent Skills for complex tasks:
  - Domain modeling (aggregate design, bounded context analysis)
  - API contract design (OpenAPI generation)
  - Infrastructure automation (K8s manifest generation)
  - Test scaffolding (contract/integration test setup)
