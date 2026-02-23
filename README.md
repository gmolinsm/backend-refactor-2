This application is a backend that provides endpoints around Signals data. A tech enthusiast on the business side has been maintaining this application, now the IT department has been tasked with taking it over. 

Initial Assessment: 
The code quality is low, the previous developer was copying/pasting from tutorials.

Todo: 
- Productionalise this application (This is purposely vague, implement what you think is necessary for this small application to work on prod)
- Spend around 4-6 hours on this, document how you spent your time.

---

## What Was Done

### 1. Clean Architecture & Service Layer

Restructured the codebase from a flat, script-style layout into a clear layered architecture:

```
app.py / main.py       — Application factory and CORS middleware
auth/                  — JWT authentication modules
core/                  — Config (Pydantic Settings) and request context
db/                    — SQLAlchemy models, session management, seed data
routes/                — FastAPI routers (API endpoint definitions)
schemas/               — Pydantic request/response models
services/              — Business logic (AssetService, MeasurementService)
tests/                 — Pytest test suite
terraform/             — Azure infrastructure as code
```

- Routes never touch the database directly — all logic lives in `services/`
- FastAPI `Depends()` used throughout for clean dependency injection (DB sessions, current user, query params)
- Pydantic v2 models enforce strict request/response contracts

---

### 2. Secure JWT Authentication with Token Revocation

- **OAuth2 password flow** — POST credentials, receive a signed JWT
- **JWT ID (JTI)** — each token gets a unique identifier stored in Redis with a TTL matching the token lifetime
- **Immediate logout** — `POST /auth/logout` deletes the JTI from Redis, revoking the token before it expires
- **Validation chain** — every protected request verifies signature + expiry + Redis JTI presence
- Passwords hashed with **bcrypt**; secrets managed via environment variables / Azure Key Vault

---

### 3. Request Traceability & Structured JSON Logging

Every HTTP request is fully observable end-to-end:

- A UUID is assigned to each request via `X-Request-ID` (accepted from upstream or generated)
- The request ID is stored in a `ContextVar` and injected into **every log record** during that request's lifecycle
- All logs emitted as **structured JSON** (`python-json-logger`) with consistent fields: `timestamp`, `level`, `logger`, `message`, `request_id`
- Uvicorn access logs routed through the same JSON handler
- Request entry/exit logged with method, path, status code, and latency
- Production-ready for ingestion into Datadog, ELK, CloudWatch, or any log aggregator

---

### 4. Comprehensive Test Suite

| Category | Details |
|---|---|
| Framework | Pytest + httpx async client |
| Database | In-memory SQLite (no external PostgreSQL needed) |
| Redis | FakeRedis stub (no real Redis needed) |
| Coverage gate | Minimum **70%** enforced in CI |
| Fixtures | Two clients: one with auth bypassed (logic tests), one with real JWT + Redis validation (auth tests) |

Tests cover: health checks, login/logout flows, protected endpoint access, pagination, statistics calculation, error cases, and invalid input handling.

---

### 5. Three-Stage CI/CD Pipeline

```
Lint  →  Unit Tests  →  Integration Tests
```

1. **Lint** — Ruff formatting check + linting (zero-tolerance)
2. **Unit Tests** — Pytest with coverage reporting and 70% minimum threshold
3. **Integration Tests** — Spins up real PostgreSQL 16 + Redis 7 via Docker services, seeds the database, starts the server, and polls `/health` until ready

---

### 6. Containerised Local Development

`docker-compose.yml` runs the full stack locally with a single command:

| Service | Image | Port |
|---|---|---|
| app | Built from `Dockerfile` | 8000 |
| db | postgres:16-alpine | 5432 |
| redis | redis:7-alpine | 6379 |

- PostgreSQL health checks gate the app container startup
- Redis runs with AOF persistence enabled
- Seed data (`assets.json`, `signal.json`, `measurements.csv`) loads automatically on first run; re-running is a no-op

---

### 7. Azure Cloud Infrastructure (Terraform)

Full IaC definition for a production Azure environment:

**Compute**
- **Azure Container Apps** — serverless hosting with managed HTTPS, auto-scaling (1–5 replicas based on concurrent HTTP requests), user-assigned managed identity, and liveness/readiness/startup probes mapped to `/health`

**Database**
- **PostgreSQL Flexible Server v16** — VNet-injected (no public endpoint), private DNS zone, 7-day backup retention, auto-generated secure password

**Cache**
- **Azure Managed Redis** — TLS-only (`rediss://`), private endpoint, private DNS zone, access-key authentication

**Networking**
- Virtual Network (10.0.0.0/16) with three dedicated subnets (Container Apps, PostgreSQL, Redis)
- Network Security Group allowing only HTTPS/HTTP inbound
- Private DNS zones for PostgreSQL and Redis name resolution
- Log Analytics Workspace for centralised Container Apps logging

**Security**
- **Azure Key Vault** — stores DB connection string, Redis connection string, and JWT secret; secrets injected into Container App at runtime via managed identity (zero hardcoded credentials)
- **Azure Container Registry** — stores built Docker images

---

### 8. API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Liveness/readiness probe — checks DB and Redis connectivity |
| `POST` | `/auth/token` | Obtain a JWT access token |
| `POST` | `/auth/logout` | Revoke the current token |
| `GET` | `/api/v1/assets` | List assets with their signals (paginated) |
| `GET` | `/api/v1/measurements/stats/{signal_id}` | Aggregate statistics for a signal (count, mean, min, max, median, std dev) |
| `GET` | `/measurements` | Legacy raw measurements endpoint (backward compatibility) |

---

### 9. Database & Performance

- SQLAlchemy 2.0 ORM with declarative models
- Indexes on `signal_id`, `asset_id`, and `timestamp` for fast time-range queries
- `joinedload` for eager relationship loading — prevents N+1 queries on assets + signals
- `pool_pre_ping` enabled for production connection health validation
- Batch inserts of measurements (1,000 per batch) for efficient seeding