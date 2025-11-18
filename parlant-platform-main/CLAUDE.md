# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Parlant Platform** is a multi-tenant SaaS for **AI-powered customer lifecycle automation** enabling automated sales, consulting, and support through intelligent agent orchestration. The platform automates customer journeys across awareness → consideration → decision → retention → loyalty stages using **Parlant agents**, **business process guidelines**, and **brand-aware decision-making**.

**Key Features:**
- **Sales Automation**: Lead qualification, product recommendations, quote generation
- **Customer Consulting**: Personalized advice, product comparisons, objection handling
- **Support Automation**: Ticket routing, FAQ resolution, escalation to live agents
- **Multi-Tenant**: Complete isolation per customer with shared infrastructure option
- **Brand-Aware**: Respect brand policies, tone, communication templates, processes
- **Analytics-Driven**: Behavior tracking, needs analysis, feedback management

**Technology Stack:** Python 3.12, FastAPI, SQLAlchemy (async), PostgreSQL with pgvector, Parlant SDK, OpenAI API

**Current Status:** v0.1.0 – Database models & API scaffolding complete; **critical gap**: Process execution engine and brand data management not yet implemented (see IMPLEMENTATION_STATUS.md)

**Business Goals:**
- 60% faster response times in customer care (automation)
- 45% higher satisfaction through personalization (context-aware interactions)
- 40-60% operational cost reduction (fewer support staff needed)
- 20-50% revenue increase (upsell/cross-sell via consulting agent)

**Reference Documentation:**
- **[ARCHITECTURE.md](./ARCHITECTURE.md)** – Complete system design, scalability, business type adaptations
- **[IMPLEMENTATION_STATUS.md](./IMPLEMENTATION_STATUS.md)** – Gap analysis and 14-item roadmap
- **[doc_agent_for_sales.md](./doc_agent_for_sales.md)** – Sales agent vision and requirements
- **[doc_project_information.md](./doc_project_information.md)** – GUIDELINES LIBRARY (17 processes), BRAND DATA (6 policy types), CUSTOMER JOURNEYS (5 phases)

## Quick Start Commands

### Development Setup
```bash
make install          # Install dependencies + pre-commit hooks (run once)
make sync            # Sync workspace after dependency changes
```

### Everyday Development
```bash
docker-compose up           # Start all services (agent-service, crm-service, postgres, redis)
make lint                   # Run pylint on packages/ and services/
make format                 # Format code with black + isort
make clean                  # Clean build artifacts and caches
```

### Testing
```bash
uv run pytest                                      # Run all tests
uv run pytest services/agent-service/tests/      # Test specific service
uv run pytest -k test_name                        # Run specific test
uv run pytest --cov=packages --cov=services      # With coverage
```

### Git Workflow
```bash
git commit -m "type[scope]: description"  # Conventional commits enforced by pre-commit hooks
# Examples: feat[auth]: add JWT refresh, fix[crm]: handle null customers
```

## Architecture

### High-Level Design
```
┌─────────────────────────────────────────────────────────┐
│         Client Applications (Multi-Channel)             │
│   Chat Widget | Mobile App | Web Dashboard | APIs       │
└─────────────────────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
┌───────▼─────────┐   ┌──▼──────────┐   ┌─▼────────┐
│ Agent Service   │   │ CRM Service │   │ Orch.    │ ← NEW
│ (Port 8002)     │   │ (Port 8003) │   │ Engine   │
│                 │   │             │   │ (Port    │
│ • Supervisor    │   │ • Products  │   │  8004)   │
│ • Sales Agent   │   │ • Orders    │   │          │
│ • Consult Agent │   │ • Customers │   │ • Journey│
│ • Care Agent    │   │ • Tickets   │   │ • Process│
│ • Tools:        │   │ • Carts     │   │ • Brand  │
│   - Product     │   │ • Interact. │   │   Data   │
│   - Order       │   │ • Journey   │   │ • State  │
│   - Cart        │   │ • Brand     │   │   Machine│
│   - Support     │   │   Data (NEW)│   │          │
└────────┬────────┘   └──┬──────────┘   └──┬───────┘
         │                │                 │
         └────────────────┼─────────────────┘
                          │
            ┌─────────────▼──────────────┐
            │ parlant-platform-common    │
            │ • Database (async)         │
            │ • Multi-tenancy RLS        │
            │ • Auth (JWT + tenant_id)   │
            │ • Models + Schemas         │
            │ • Monitoring + Logging     │
            └─────────────┬──────────────┘
                          │
          ┌───────────────┼───────────────┐
          │               │               │
    ┌─────▼─────┐   ┌────▼────┐   ┌─────▼──────┐
    │ PostgreSQL│   │  Redis  │   │  Elasticsearch
    │  (Primary)│   │ (Session)│   │  (Search)
    │           │   │          │   │
    │ • Models  │   │ • Cache  │   │ • Products
    │ • RLS     │   │ • Rate   │   │ • Orders
    │ • soft    │   │   limit  │   │ • Interact.
    │   delete  │   │ • Memory │   │
    │           │   │          │   │
    └───────────┘   └──────────┘   └────────────┘

    (Optional: Pinecone for vector search at scale)
```

**Component Roles:**
- **Agent Service:** Conversational AI agents (sales, consulting, support)
- **CRM Service:** Data management and business logic for orders, customers, products
- **Orchestration Engine:** Process execution, journey routing, brand policy enforcement [NEW]
- **parlant-platform-common:** Shared infrastructure (auth, database, multi-tenancy)

### Key Architectural Patterns

**1. Workspace-Based Monorepo (UV Package Manager)**
- Single `pyproject.toml` at root with workspace members
- All packages/services share dependencies
- Run `uv sync --all-packages` after adding new dependencies

**2. Shared Library Pattern**
- `parlant-platform-common`: database layer, auth, multi-tenancy, shared schemas
- Services depend on common package and extend with domain logic
- Keeps cross-cutting concerns centralized

**3. Multi-Tenancy by Design**
- Every data model has `tenant_id` discriminator
- Tenant context extracted from JWT claims via middleware
- Automatic row-level security filtering on all queries
- Supports three isolation strategies: discriminator (current), schema-based, or isolated DB

**4. Async-First Database Access**
- SQLAlchemy 2.0+ with asyncpg driver
- All database operations are non-blocking
- Connection pooling: 20 size, 10 overflow
- Query timeout: 60 seconds per connection

**5. Soft Deletes for Audit Trail**
- Business entities deleted via soft delete (set `deleted_at` timestamp)
- Data archival without loss
- Automatic filtering of deleted records in queries

### Base Model Hierarchy

All data models inherit from mixins composed into base classes:

```python
BaseModel              # UUID primary key + timestamps (created_at, updated_at)
TenantBaseModel        # ↑ + tenant_id (most common)
SoftDeleteBaseModel    # UUID + timestamps + deleted_at
TenantSoftDeleteBaseModel  # ↑ + tenant_id (default for business entities)
AuditedBaseModel       # Full audit trail (created_by, updated_by, etc.)
```

When creating new models, use `TenantSoftDeleteBaseModel` as the default base class for business entities.

## Business Requirements & Automation Goals

The platform automates three core customer lifecycle phases via intelligent agents:

### GUIDELINES LIBRARY (17 Processes)
From `doc_project_information.md` – defines how agents handle customer interactions:

**Products (1.1-1.10):** Suggest similar, upsell, cross-sell, find product, description, features, promotions, pricing, other info
**Orders (2.1-2.9):** Guidance, confirmation, lookup, changes, shipping, cancellation, exchange/return
**Payment (3.1-3.3):** Guidance, confirmation, method changes
**Support (4.1-5.1):** Issue reporting, information lookup

See [doc_project_information.md](./doc_project_information.md) for detailed process definitions.

### BRAND DATA (6 Policy Categories)
From `doc_project_information.md` – brand-specific configurations that control agent behavior:

1. **Sales Policies:** Fixed/negotiated pricing, payment methods, delivery, fraud rules, warranty, promotions
2. **Customer Policies:** Segmentation, ranking criteria, tier policies, blocking rules
3. **Legal Policies:** Data privacy, legal disputes, compliance requirements
4. **Communication:** Tone, style, persona, response templates
5. **Situation Handling:** Product consultation, price negotiation, payment, delivery, complaint handling
6. **Response Templates:** Email, SMS, chat templates (for compliance-heavy industries)

### CUSTOMER JOURNEYS CATALOG (5 Stages)
From `doc_project_information.md` – customer lifecycle automation:

1. **Awareness:** Show products, invite to consultation
2. **Consideration:** Product details, comparisons, promotions, Q&A
3. **Decision/Conversion:** Cart reminders, ordering, payment, upsell/cross-sell
4. **Retention:** Thank you, surveys, warranty intro
5. **Loyalty:** Post-purchase support, programs, new journeys

## Scalability Tiers & Business Type Adaptations

From `ARCHITECTURE.md` – scale the platform based on customer type and volume:

| Tier | Business Type | Throughput | Cost | Isolation | Features |
|------|---|---|---|---|---|
| **Tier 1** | SME / Retail / D2C | 5 req/sec | $50-200/mo | Logical (shared pool) | Simple recommender, rule-based discounts, 24/7 chat |
| **Tier 2** | B2B / Distributors / Mid-Market | 100+ req/sec | $1-5K/mo | Dedicated resources | Quote engine, contracts, complex pricing, multiple agents |
| **Tier 3** | E-commerce / Enterprise | 1000+ req/sec | $5-50K/mo | Hybrid (dedicated cluster) | Multi-agent swarms, ML personalization, A/B testing |
| **Tier 4** | Institutional / Regulated | Unlimited | $10K-50K+/mo | Fully isolated | Canned responses (no LLM generation), compliance mode, audit logs |

**Example Configs:**
- **SME Coffee Shop:** 100 customers, 10 SKUs → Shared Tier 1, simple product recommender
- **B2B Distributor:** 500 business customers, 1000 SKUs → Dedicated Tier 2, quote + contract engine
- **E-commerce Chain:** 100K customers, 10K SKUs → Hybrid Tier 3, behavioral ML, segment-specific agents
- **Bank:** Millions of users, sensitive data → Isolated Tier 4, canned responses only, HIPAA compliance

See [ARCHITECTURE.md Section 3](./ARCHITECTURE.md#business-type-adaptations) for full business type guides.

## Key Implementation Gaps (Critical Path)

**Status Overview:**
- ✅ Database models complete (Product, Order, Customer, Journey, Ticket, etc.)
- ✅ API scaffolding done (products, orders, customers, tickets, etc.)
- ⚠️ **CRITICAL:** Process execution engine NOT implemented
- ⚠️ **CRITICAL:** BRAND DATA models NOT implemented
- ⚠️ **CRITICAL:** Journey orchestration logic NOT implemented
- 🟡 Agent tools are mocked (not integrated with real APIs)

**Implementation Timeline:**
1. **Weeks 1-2:** Brand Data models + APIs (foundational)
2. **Weeks 3-4:** Process execution engine + journey orchestration (critical path)
3. **Weeks 5-6:** Tool integration + testing
4. **Weeks 7+:** Monitoring, security, performance tuning

See [IMPLEMENTATION_STATUS.md](./IMPLEMENTATION_STATUS.md) for detailed gap analysis and roadmap.

## Technology Stack

| Component | Technology | Notes |
|-----------|-----------|-------|
| Language | Python 3.12+ | Type hints mandatory (mypy disallow_untyped_defs) |
| Web Framework | FastAPI 0.115.0+ | Auto-generates OpenAPI docs at `/docs` |
| App Server | Uvicorn + Gunicorn (prod) | Gunicorn with 4 workers in production |
| Database | PostgreSQL 18 + pgvector 0.3.4 | Vector similarity search support |
| ORM | SQLAlchemy 2.0.36+ (async) | asyncpg driver for non-blocking queries |
| Caching | Redis 8-alpine | Sessions, rate limiting, query caching |
| Authentication | python-jose[cryptography] + passlib[bcrypt] | JWT tokens, bcrypt password hashing |
| Agent Framework | Parlant SDK 0.1.0+ | Custom agent orchestration |
| LLM | OpenAI API 1.54.0+ | Via tiktoken for tokenization |
| ML/Data | scikit-learn, pandas, numpy, nltk | CRM service ML features |
| Testing | pytest 8.3.0+ + pytest-asyncio + pytest-cov | Async test support in auto mode |
| Code Quality | pylint, mypy, ruff | Pre-commit hooks enforce quality |
| Containerization | Docker (multi-stage builds) | Separate dev/prod configurations |

## Database Configuration

### Connection String
PostgreSQL async connection (set in `.env`):
```
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/parlant_platform
```

### Migrations
Uses Alembic for schema migrations:
```bash
# Auto-generate migration after model changes
python scripts/migrate.py revision --autogenerate -m "description"

# Apply migrations
python scripts/migrate.py upgrade head

# Rollback one revision
python scripts/migrate.py downgrade -1
```

### Common Query Patterns

**Get session with automatic tenant filtering:**
```python
from parlant_platform_common.database import get_tenant_session

async def my_endpoint(session=Depends(get_tenant_session)):
    # Session automatically filters by current tenant
    customers = await session.execute(
        select(Customer).where(Customer.status == "ACTIVE")
    )
```

**Manual transaction:**
```python
from parlant_platform_common.database import DatabaseManager

db = DatabaseManager(...)
async with db.transaction():
    # All operations auto-rollback on exception
    await session.execute(...)
```

## Service Ports

When running `docker-compose up`:
- **Agent Service:** http://localhost:8002 (FastAPI docs at `/docs`)
- **CRM Service:** http://localhost:8003 (FastAPI docs at `/docs`)
- **PostgreSQL:** localhost:5432
- **Redis:** localhost:6379

Note: Services run on port 8000 internally, but docker-compose exposes them on 8002/8003.

## Code Quality & Linting

### Type Checking (Mypy)
- **Enforced:** All functions must have type hints (`disallow_untyped_defs = true`)
- **Pydantic plugin:** Enabled for FastAPI models
- **Run:** `uv run mypy packages/ services/`

### Linting (Pylint)
- **Configured:** `.pylintrc` (strict rules)
- **Extensions:** pydantic, browser_use
- **Fail under score:** 10/10 required
- **Run:** `make lint`

### Code Format (Ruff + Black + isort)
- **Target:** Line length 100, Python 3.12
- **Rules:** E, W, F, I, N, UP, ANN, B, C4, DTZ, T20, SIM
- **Run:** `make format`

### Pre-Commit Hooks
All commits run through `.pre-commit-config.yaml`:
1. Trailing whitespace trimmed
2. File formatting (YAML, JSON, TOML)
3. Private key detection
4. Pylint linting
5. **GitLint:** Enforces conventional commits (type[scope]: description)

Allowed commit types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `chore`, `ci`, `revert`

Example: `git commit -m "feat[database]: add pgvector support"`

## Coding Standards & Conventions

### OOP Class Construction

**Class Inheritance:**
- Build proper OOP class inheritance hierarchies
- Use base classes and mixins for shared functionality
- Leverage `super()` for parent class method calls
- Follow the base model hierarchy pattern (see "Base Model Hierarchy" section)

### Function Design

**Input/Output Models:**
- Always create Pydantic `BaseModel` classes for function inputs and outputs
- Use descriptive names: `CreateCustomerRequest`, `CustomerResponse`, `UpdateOrderInput`
- Enables type safety, validation, and automatic API documentation

**Function Documentation:**
- Add docstrings/comments for every function
- Document parameters, return values, and any exceptions
- Use Google or NumPy style docstrings

**Scalable Variables:**
- Use constants for values that may change or need easy maintenance
- Avoid magic numbers in code
- Example: Instead of `timeout=30`, use `timeout=DEFAULT_TIMEOUT`

### Code Reusability

**Utils Folder:**
- Place reusable utility functions in `utils/` folders
- Reduce code duplication by extracting common logic
- Organize utils by domain (e.g., `utils/validation.py`, `utils/formatting.py`)

### Python Best Practices

**Leverage Python Features:**
- Use `super()` for parent class method calls
- Use `reduce()`, `map()`, `filter()` for functional programming patterns
- Use `yield` for generators when dealing with large datasets
- Use NumPy broadcasting for efficient array operations
- Prefer list comprehensions and generator expressions

**Time Complexity:**
- Restrict functions with time complexity over O(n²)
- Use vectorized operations (NumPy/Pandas) or broadcasting instead of nested loops
- For PyTorch operations, use masks and broadcasting to avoid nested iterations
- Profile code to identify bottlenecks

**Method Types:**
- **Instance methods:** Operate on instance data (`self`)
- **Class methods:** Operate on class data (`@classmethod`, `cls`)
- **Static methods:** Utility functions that don't need instance/class access (`@staticmethod`)
- **Properties:** Use `@property` decorator for computed attributes
- Choose the appropriate method type based on usage

**Variable Naming and References:**
- Be careful with identical variable names in nested scopes
- Be mindful of pointer structures in Python (mutable defaults, list/dict references)
- Avoid shadowing built-in names
- Use descriptive names to avoid confusion

### Example: Well-Structured Code

```python
from typing import List, Optional

import numpy as np
from pydantic import BaseModel

from parlant_platform_common.config import MAX_BATCH_SIZE, DEFAULT_TIMEOUT


class ProcessDataRequest(BaseModel):
    """Request model for data processing."""
    dataPoints: List[float]
    batchSize: Optional[int] = None


class ProcessDataResponse(BaseModel):
    """Response model for processed data."""
    result: List[float]
    processedCount: int


class DataProcessor:
    """Processes data using efficient vectorized operations."""

    def __init__(self, config: dict) -> None:
        """Initialize the data processor with configuration."""
        self.config = config
        self.maxBatchSize = config.get("max_batch_size", MAX_BATCH_SIZE)

    def processBatch(self, request: ProcessDataRequest) -> ProcessDataResponse:
        """
        Process a batch of data points.

        Args:
            request: Input data with data points and optional batch size

        Returns:
            Processed data response with results and count
        """
        batchSize = request.batchSize or self.maxBatchSize
        dataArray = np.array(request.dataPoints)
        processedData = self._applyTransformation(dataArray)
        return ProcessDataResponse(
            result=processedData.tolist(),
            processedCount=len(processedData)
        )

    def _applyTransformation(self, data: np.ndarray) -> np.ndarray:
        """Private method to apply transformation using broadcasting."""
        # Use NumPy broadcasting instead of nested loops (O(n) vs O(n²))
        return data * 2.0 + 1.0
```

## Testing Strategy

### Test Structure
- Unit tests: `packages/*/tests/` and `services/*/tests/`
- Markers: `@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.slow`
- Async tests: Automatically detected and run with `pytest-asyncio` in auto mode

### Running Tests
```bash
uv run pytest                              # All tests
uv run pytest -m unit                     # Only unit tests
uv run pytest -m integration              # Only integration tests
uv run pytest --cov=packages --cov-report=html  # With coverage report
uv run pytest services/crm-service/tests/ # Service-specific
uv run pytest -k test_customer_creation   # Single test by name
```

### Test Fixtures & Mocking
- Use `pytest.mark.asyncio` for async tests (pytest-asyncio handles it)
- Mock database with `pytest-mock`: `mocker.patch(...)`
- HTTP testing: Use `httpx.AsyncClient` for FastAPI app testing
- Database: Create test databases or use in-memory SQLite for unit tests

## Configuration Management

### Environment Variables
Copy `.env.example` to `.env` and customize:
```bash
# Database
DATABASE_URL=postgresql+asyncpg://parlant:password@localhost:5432/parlant_platform
REDIS_URL=redis://:password@localhost:6379/0

# Authentication
JWT_SECRET_KEY=your-secret-key
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30

# AI/ML
OPENAI_API_KEY=sk-your-key

# Service
LOG_LEVEL=debug
ENVIRONMENT=development
```

### Configuration Pattern
- Use `pydantic-settings` for environment-based configuration
- Place service-specific config in `services/{service}/config.py`
- Shared config in `parlant-platform-common/config.py` (business enums, constants)

## Orchestration Engine (In Development)

The Orchestration Engine will manage process execution, journey routing, and brand policy enforcement. **Not yet implemented – see ARCHITECTURE.md Section 7 for implementation timeline.**

### Expected Architecture (Post-Implementation)

**Key Components:**
1. **Process Executor** – Executes the 17 GUIDELINES processes step-by-step
2. **Journey Manager** – Tracks & transitions customers through 5-phase journeys
3. **Brand Policy Reader** – Loads brand-specific policies (pricing, communication, compliance)
4. **State Machine** – Manages conversation state and branching logic
5. **Frequency Tracker** – Avoids question fatigue by tracking interaction history

**Expected Data Flow:**

```
Customer Message
    ↓
Agent Service → Fetch Journey Phase (GET /orchestration/journeys/{customer_id})
    ↓
Determine Process (from GUIDELINES LIBRARY based on phase + intent)
    ↓
Load Brand Policies (GET /crm/brand-data/{tenant_id})
    ↓
Execute Process Steps (via Orchestration Engine)
    ├─ Fetch data (products, orders, customer profile)
    ├─ Apply brand rules (pricing, tone, templates)
    ├─ Check constraints (frequency limits, selection limits)
    └─ Generate response
    ↓
Update Journey (if milestone reached: POST /orchestration/journeys/{id}/transition)
    ↓
Return Response + Analytics Log
```

### How to Work with It (Once Implemented)

**1. Adding a New GUIDELINES Process:**
- Define process in `orchestration/processes/{process_id}.yaml` (steps, branching, tools)
- Map to journey phases in `orchestration/journey-process-mappings.yaml`
- Register in orchestration engine config

**2. Adding Brand Policies:**
```python
# POST /crm/brand-data/{tenant_id}/sales-policies
{
    "pricing_model": "dynamic",
    "discount_rules": [
        {"segment": "VIP", "discount_percent": 20},
        {"segment": "regular", "discount_percent": 10}
    ],
    "negotiation_allowed": true,
    "max_discount": 40
}
```

**3. Testing Journey Flows:**
```bash
# Simulate customer progression through journey
pytest tests/orchestration/test_journey_flows.py -k "awareness_to_consideration"
```

See `ARCHITECTURE.md` Section 7 for implementation roadmap (Weeks 1-4).

## Common Development Tasks

### Adding a New Data Model
1. Create model file in `packages/parlant-platform-common/src/parlant_platform_common/database/models/`
2. Inherit from `TenantSoftDeleteBaseModel` (typical) or appropriate base class
3. Define columns with proper types and constraints
4. Add composite indexes for multi-tenant queries (tenant_id + query columns)
5. Create corresponding Pydantic schema in `packages/parlant-platform-common/src/parlant_platform_common/schemas/`
6. Generate migration: `python scripts/migrate.py revision --autogenerate -m "add xyz model"`
7. Apply migration: `python scripts/migrate.py upgrade head`

### Adding an API Endpoint
1. Create endpoint function in `services/{service}/src/{service}/api/*.py`
2. Use `Depends(get_tenant_session)` for automatic tenant context
3. Use `Depends(get_current_user)` for authentication
4. Validate input with Pydantic schemas
5. Return appropriate HTTP status codes
6. FastAPI automatically generates OpenAPI docs at `/docs`

### Working with Multi-Tenancy
- Always use `get_tenant_session()` dependency for session
- Never manually construct queries without tenant filtering
- Tenant context is set automatically via JWT middleware
- Test multi-tenant isolation in integration tests

### Running a Single Service
```bash
# Start just one service (useful for focused development)
docker-compose up agent-service  # or crm-service, postgres, redis
```

## Documentation & References

### FastAPI
- Auto-generated docs at http://localhost:8002/docs (Swagger UI)
- Auto-generated ReDoc at http://localhost:8002/redoc
- OpenAPI schema at http://localhost:8002/openapi.json

### SQLAlchemy
- Uses async context managers for session lifecycle management
- All queries are awaited (async/await pattern)
- Use `select()` API (not Query API) for type safety

### Parlant SDK
- Agent orchestration framework (in agent-service)
- Manages agent lifecycle, tool execution, and response generation
- See `services/agent-service/src/agent_service/parlant_manager.py`

## Debugging Tips

### Database Queries
Enable SQL logging to see generated queries:
```python
import logging
logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)
```

### FastAPI Request/Response
Use Uvicorn's verbose mode:
```bash
uvicorn main:app --reload --log-level debug
```

### Async Issues
- Use `pytest-asyncio` for async test debugging
- Check for missing `await` statements (linting catches these)
- Monitor event loop with `asyncio.run_coroutine_threadsafe()`

### Pre-Commit Debugging
Skip hooks temporarily for debugging:
```bash
git commit --no-verify  # Only use for debugging, fix issues before pushing
```

## Project Structure - Deep Dive

### Common Package (`packages/parlant-platform-common/`)
The shared foundation for all services. Contains:
- **database/**: ORM models, session management, migrations
- **auth/**: JWT token generation/validation, password hashing, FastAPI dependencies
- **multi_tenancy/**: Tenant context management, RLS filtering, middleware
- **schemas/**: Pydantic request/response schemas for shared entities
- **monitoring/**: Logging setup, observability hooks
- **config.py**: Business configuration (enums for tenant tiers, customer segments, order statuses, etc.)

### Service Layout
Both `agent-service` and `crm-service` follow the same pattern:
```
src/{service_name}/
├── main.py              # FastAPI app entry point, middleware setup
├── api/                 # API endpoint definitions (organized by resource)
├── services/            # Business logic and domain operations
├── tools/               # Service-specific tools (agent-service has analytics_tools)
├── config.py            # Service-specific configuration
└── __init__.py
```

## Important Files Reference

| File | Purpose |
|------|---------|
| `pyproject.toml` | Root workspace config (UV members, dependencies, tool configs) |
| `.env.example` | Environment variable template – copy and customize to `.env` |
| `Makefile` | Development automation (install, lint, format, clean) |
| `.pre-commit-config.yaml` | Git hooks for code quality and commit validation |
| `.pylintrc` | Pylint configuration (strict rules) |
| `docker-compose.yml` | Development environment (services with hot-reload) |
| `docker-compose.prod.yml` | Production environment (multi-replica, resource limits) |
| `scripts/migrate.py` | Alembic migration helper |
| `scripts/commit_rules.py` | Conventional commit validation rules |

## Troubleshooting

### "ModuleNotFoundError" after new dependencies
```bash
make sync  # Resync workspace
```

### Docker container won't start
```bash
docker-compose down -v  # Remove volumes and restart
docker-compose up --build
```

### Pre-commit hook fails
Most common issues:
1. **Pylint:** Run `make format` first, then `make lint` to fix issues
2. **GitLint:** Use conventional commit format: `type[scope]: description`
3. **Private key detected:** Ensure `.env` is in `.gitignore`

### Type checking failures
```bash
uv run mypy packages/ services/  # Check what mypy complains about
```

All functions must have type hints. Use `None`, `str`, `int`, `list[T]`, etc. explicitly.

### Async timeout in tests
Increase pytest timeout for slow operations:
```bash
uv run pytest --timeout=30  # 30 second timeout per test
```

## Development Checklist for Business Requirements

When implementing features, ensure alignment with business requirements from the three key catalogs:

### GUIDELINES LIBRARY Compliance
- [ ] Processes 1.1-1.10 (Products): Can agents search, recommend, upsell, cross-sell?
- [ ] Processes 2.1-2.9 (Orders): Can agents help with order lookup, changes, cancellation, returns?
- [ ] Processes 3.1-3.3 (Payment): Can agents handle payment guidance and method changes?
- [ ] Process 4.1 (Support): Can agents create tickets and escalate to humans?
- [ ] Fatigue Management: Does frequency tracker prevent repeated questions?
- [ ] Selection Limits: Do agents auto-proceed when limits reached?
- [ ] Exit Mechanisms: Can agents transfer to live agent/department?
- [ ] Customer Tier Lookup: Do agents check customer ranking before certain actions?

### BRAND DATA Enforcement
- [ ] Pricing Policies: Agent uses correct pricing (fixed/negotiated/dynamic)?
- [ ] Communication Style: Response tone matches brand guidelines?
- [ ] Response Templates: Sensitive interactions use approved templates?
- [ ] Compliance Rules: Legal policies respected (privacy, disputes)?
- [ ] Process Handling: Situation-specific processes followed (refunds, complaints)?
- [ ] Multi-Tenant Isolation: Brand policies loaded per tenant_id?

### CUSTOMER JOURNEYS Routing
- [ ] Phase Detection: System correctly identifies customer's current phase?
- [ ] Phase Transitions: Triggers for moving between phases defined and tested?
- [ ] Phase-Appropriate Actions: Each phase executes correct processes?
- [ ] Metrics Tracked: Journey progression, touchpoints, conversion value recorded?
- [ ] Upsell Timing: Upsell/cross-sell timed for decision & loyalty phases only?

### Scalability & Multi-Tenancy
- [ ] Tenant Filtering: All queries include `WHERE tenant_id = {tenant_id}`?
- [ ] Cost Attribution: Endpoint costs attributed to correct tenant?
- [ ] Rate Limiting: Tenant rate limits enforced (10 req/sec per tier)?
- [ ] Data Isolation: No cross-tenant data leaks in caching, memory?
- [ ] Performance: <2s latency for process execution at scale?

### Testing Requirements
- [ ] Unit tests for each GUIDELINES process (17 tests)
- [ ] Integration tests for journey transitions (5 tests)
- [ ] Multi-tenant isolation tests (verify no cross-tenant queries)
- [ ] Brand policy enforcement tests (verify policies applied)
- [ ] Load tests for process execution (1000 concurrent conversations)

---
