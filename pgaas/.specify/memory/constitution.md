<!--
SYNC IMPACT REPORT
===================
Version Change: 1.0.0 → 2.0.0
Constitution Type: Major amendment (DDD principles added, Skills concept integrated)

Principles Modified:
- None renamed

Principles Added:
- Domain-Driven Design (DDD) - NEW Principle VII

Sections Added:
- Skills-Based Agent Collaboration (new subsection under Development Workflow)
- DDD Strategic Design Patterns (new subsection under Core Principles)
- Ubiquitous Language requirement
- Bounded Context enforcement

Sections Modified:
- Development Workflow: Extended with Skills concept for agent specialization
- Technology Stack: Added DDD tactical patterns requirement
- Project Structure guidance: Updated to reflect DDD layered architecture

Templates Status:
- .specify/templates/plan-template.md: ✅ UPDATED (DDD constitution check, layered architecture structure)
- .specify/templates/spec-template.md: ✅ UPDATED (ubiquitous language, aggregates, domain events, repositories)
- .specify/templates/tasks-template.md: ✅ UPDATED (domain/application/infrastructure/presentation layer tasks, Skills guidance)
- .claude/commands/*.md: ✅ Compatible (Skills concept aligns with existing agent architecture)

Follow-up TODOs:
- Create docs/ubiquitous-language.md template for domain glossary
- Create docs/bounded-context-map.md template for strategic design
- Document example Skills for DDD modeling workflows
- Add ADR template for architectural decisions
- Consider creating example aggregate implementation as reference
-->

# PGaaS Constitution

## Core Principles

### I. Test-First Development (NON-NEGOTIABLE)

**TDD is mandatory across all implementation work:**

- Tests MUST be written BEFORE implementation code
- Tests MUST fail initially (Red phase)
- Implementation proceeds only after test approval and failure verification (Green phase)
- Refactoring occurs only after tests pass (Refactor phase)
- No production code ships without corresponding tests
- Domain model tests verify business invariants and rules

**Rationale**: TDD ensures correctness from the start, provides living documentation, enables confident refactoring, and teaches the discipline required for production database services. In DDD context, tests validate domain logic correctness.

### II. Infrastructure as Code (IaC)

**All infrastructure MUST be defined, versioned, and deployed via code:**

- No manual infrastructure changes in any environment
- All Kubernetes manifests, Helm charts, Terraform/Pulumi configs versioned in git
- Infrastructure changes follow the same review process as application code
- Environments MUST be reproducible from code alone
- IaC templates MUST be testable and linted before deployment

**Rationale**: IaC eliminates configuration drift, enables reliable disaster recovery, supports learning through code review, and provides audit trails for all infrastructure changes.

### III. API-First Design

**All functionality MUST be exposed through well-defined APIs:**

- OpenAPI/Swagger specifications written before implementation
- Contract tests verify API compliance
- RESTful conventions followed unless justified otherwise
- JSON input/output as primary format; support structured logging
- CLI tools consume the same APIs as external clients
- APIs expose domain operations, not database CRUD

**Rationale**: API-first design enforces clear boundaries, enables independent testing, supports multiple clients, and creates a clear learning path for understanding system capabilities. APIs should reflect domain language, not technical implementation.

### IV. Cloud-Native Architecture

**System design MUST align with cloud-native principles:**

- Services MUST be stateless (state in PostgreSQL or event store only)
- Configuration via environment variables and ConfigMaps/Secrets
- Health/readiness endpoints required for all services
- Graceful shutdown and signal handling mandatory
- Horizontal scaling MUST be possible without code changes
- 12-factor app methodology guides design decisions
- Domain logic isolated from infrastructure concerns

**Rationale**: Cloud-native patterns enable Kubernetes orchestration, support learning modern deployment practices, and prepare for production-grade operations. Separation of domain from infrastructure enables domain model portability.

### V. AI-Assisted Engineering

**AI tooling (Claude Code, GitHub Copilot, etc.) is a deliberate practice partner:**

- AI agents assist with research, planning, and implementation
- AI-generated code MUST be reviewed and understood before merging
- Constitution and templates guide AI behavior
- Learning goals supersede speed: understand what AI generates
- Document AI-assisted workflows for reproducibility
- **Skills** provide specialized agent capabilities for complex tasks
  - Domain modeling Skills for bounded context identification
  - Tactical pattern Skills for aggregate design
  - API design Skills for contract-first development

**Rationale**: AI assistance accelerates learning by providing context-aware suggestions, automating boilerplate, and offering alternative approaches, but human understanding remains paramount. Skills enable delegation of specialized tasks while maintaining quality.

### VI. Learning-Oriented Documentation

**Documentation MUST teach, not just describe:**

- Every feature includes quickstart.md with hands-on examples
- Architecture Decision Records (ADRs) document why, not just what
- README explains "why" and "how", not just "what"
- Code comments explain non-obvious decisions, not obvious syntax
- Runbooks for operational procedures included
- **Ubiquitous Language** glossary maintained and referenced
- Bounded context maps document domain boundaries

**Rationale**: Since this is a learning project, documentation serves as both reference and teaching material for building on-prem database platforms. DDD concepts require clear documentation to ensure shared understanding.

### VII. Domain-Driven Design (DDD)

**Domain logic MUST be modeled explicitly using DDD tactical and strategic patterns:**

**Strategic Design (System-wide):**
- Identify **Bounded Contexts** and define clear boundaries
- Create **Context Maps** showing relationships between contexts
- Maintain a **Ubiquitous Language** within each context
- Document domain **Events** that signal state changes
- Anti-Corruption Layers protect domain model from external dependencies

**Tactical Design (Code-level):**
- Model core domain with **Entities**, **Value Objects**, **Aggregates**
- **Aggregate Roots** enforce invariants and transactional boundaries
- **Domain Services** encapsulate domain logic that doesn't belong to entities
- **Repositories** abstract persistence (only for aggregate roots)
- **Domain Events** communicate between aggregates
- Application Services orchestrate use cases, delegate to domain
- Infrastructure layer implements technical concerns (DB, K8s, HTTP)

**Layered Architecture:**
```
Domain Layer (core business logic, no dependencies)
  ↑
Application Layer (use cases, orchestration)
  ↑
Infrastructure Layer (DB, K8s, APIs, external systems)
  ↑
Presentation Layer (REST API, CLI)
```

**Enforcement:**
- Domain layer MUST NOT depend on infrastructure
- Aggregate boundaries MUST be respected (no direct references across aggregates)
- Business rules MUST live in domain entities/services, not application layer
- Persistence ignorance: domain models don't know about ORMs
- Use dependency inversion: domain defines interfaces, infrastructure implements

**Rationale**: DDD aligns code with business domain, improves maintainability, enables ubiquitous language between technical and domain experts, and isolates domain complexity from technical complexity. Critical for learning to build complex, evolving systems.

## Technology Stack

**Mandated Technologies:**

- **Language**: Python 3.11+ (primary), Shell (infrastructure scripts)
- **Package Manager**: uv (fast Rust-based package manager)
- **Database**: PostgreSQL 15+ (event store optional for event sourcing)
- **Orchestration**: Kubernetes 1.28+
- **IaC**: Helm 3+ (Kubernetes), Terraform/Pulumi (cloud resources if needed)
- **Testing**: pytest (Python), kind/minikube (local Kubernetes)
- **API Framework**: FastAPI (supports OpenAPI auto-generation, dependency injection for DDD)
- **CI/CD**: GitHub Actions (or equivalent with IaC definitions)
- **DDD Support**: Pydantic (Value Objects), dataclasses (Entities), SQLAlchemy (Repository pattern)

**Technology Decision Criteria:**

- Production-readiness and community support
- Learning value for on-prem database operations
- Open-source and well-documented
- Supports DDD patterns (dependency injection, clean separation of concerns)
- Complexity justified by clear benefit

## Development Workflow

**Feature Development Process:**

1. **Specification** (`/speckit.specify`): Define user stories, domain events, success criteria
   - Identify core domain entities and value objects
   - Define ubiquitous language terms
2. **Planning** (`/speckit.plan`): Research, design domain model, define contracts
   - Bounded context identification
   - Aggregate design (roots, boundaries, invariants)
   - Domain events specification
   - Anti-corruption layer design if needed
3. **Task Generation** (`/speckit.tasks`): Break down into independent, testable tasks
   - Domain layer tasks (entities, value objects, aggregates)
   - Application layer tasks (use cases)
   - Infrastructure layer tasks (repositories, K8s)
4. **Implementation** (`/speckit.implement`): Execute tasks with TDD discipline
   - Write domain model tests first (invariants, business rules)
   - Implement domain logic (Red → Green → Refactor)
   - Write application service tests
   - Implement orchestration
   - Write infrastructure tests
   - Implement persistence/K8s integration
   - **Commit after each TDD cycle** (Red → Green → Refactor → Commit)
5. **Review**: Code review checks constitution compliance
6. **Deploy**: IaC-based deployment to target environment

**Skills-Based Agent Collaboration:**

When complex tasks require specialized expertise, leverage **Skills** to delegate work:

- **Domain Modeling Skills**: Bounded context analysis, aggregate design, event storming
- **API Design Skills**: OpenAPI contract creation, RESTful resource modeling
- **Infrastructure Skills**: Kubernetes manifest generation, Helm chart development
- **Testing Skills**: Contract test generation, integration test scaffolding

**Using Skills:**
- Identify tasks requiring specialized knowledge (e.g., "design aggregate for DatabaseInstance")
- Invoke relevant Skill with clear context and acceptance criteria
- Review Skill output against constitution principles
- Integrate Skill results into feature implementation

**Constitution Compliance Checklist (per feature):**

- [ ] Tests written before implementation
- [ ] Each TDD cycle committed (Red → Green → Refactor → Commit)
- [ ] Domain model isolated from infrastructure
- [ ] Aggregate boundaries enforced
- [ ] Ubiquitous language documented and used consistently
- [ ] API contracts defined and tested
- [ ] Infrastructure defined as code
- [ ] Documentation includes learning examples
- [ ] Cloud-native principles followed (stateless, config externalized, health checks)
- [ ] AI assistance documented if significant

## Governance

**Amendment Procedure:**

- Constitution changes require explicit justification
- Version bumped per semantic versioning:
  - **MAJOR**: Principle removed or redefined (breaking change)
  - **MINOR**: New principle or section added
  - **PATCH**: Clarifications, wording improvements
- Templates updated to reflect constitutional changes
- All open PRs re-evaluated against new constitution

**Compliance & Reviews:**

- All PRs MUST pass constitution compliance check
- Complexity or principle violations MUST be justified in plan.md
- Review comments may reference specific principles (e.g., "Violates Principle VII: domain logic in infrastructure layer")
- Continuous improvement: retrospectives identify constitutional friction points
- DDD violations (e.g., anemic domain model, aggregate boundary breaks) flagged in reviews

**Living Document:**

This constitution evolves with project needs. Propose amendments via PR with:
- Rationale for change
- Impact analysis on existing code/templates
- Migration plan if breaking change

**Version**: 2.1.0 | **Ratified**: 2025-12-20 | **Last Amended**: 2026-03-01
