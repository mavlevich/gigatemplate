# GigaTemplate

> Modern Fullstack Starter Template & Engineering Benchmark Lab.
> FastAPI, Pydantic v2, PostgreSQL, React, TypeScript, Tailwind CSS, and Docker Compose.

---

## 🎯 Vision & Philosophy

**GigaTemplate** serves two primary purposes:
1. **Production-Ready Reference Core**: A pragmatic, battle-tested foundation for new web applications. Fast setup, reproducible environment, end-to-end type safety, and clean vertical-slice architecture.
2. **Benchmark & PoC Lab**: An isolated sandbox for testing, profiling, and benchmarking modern high-performance libraries (Polars, msgspec, DuckDB, Taskiq, Granian) before adopting them in production.

```
                   ┌──────────────────────────────────────┐
                   │             GigaTemplate             │
                   └──────────────────┬───────────────────┘
                                      │
          ┌───────────────────────────┴───────────────────────────┐
          ▼                                                       ▼
[ Stable Core ]                                        [ Lab & Benchmarks ]
- FastAPI + Pydantic v2 + PostgreSQL                   - Isolated benchmarks & PoCs
- React 19 + TypeScript + Vite + Tailwind CSS          - Serialization: Pydantic v2 vs msgspec
- End-to-end type safety (OpenAPI codegen)             - Data: Pandas vs Polars vs DuckDB
- Strict CI, Alembic migrations, integration tests     - Profiling: RPS, latency, memory (py-spy)
```

---

## 🛠 Stack

| Layer | Technology | Rationale |
|---|---|---|
| **Backend API** | **FastAPI + Pydantic v2** | Rust-based validation core (`pydantic-core`), native OpenAPI 3.1, strict typing. |
| **Settings** | **pydantic-settings** | Type-safe environment variable parsing at startup. |
| **Database** | **PostgreSQL + SQLAlchemy 2.0 (async) + Alembic** | Reliable relational DB, strict async migrations, clear separation of DB models and API DTOs. |
| **Financial / Decimal Data** | **`Decimal` / Integer units (cents)** | Strict prohibition of `float` for money calculations to eliminate IEEE 754 precision issues. |
| **Frontend** | **React + Vite + TypeScript (Strict)** | Lightweight modern UI with zero runtime bloat. |
| **Styling & UI** | **Tailwind CSS + shadcn/ui** | Copy-paste modular components, CSS variables, zero runtime overhead. |
| **API Contract** | **Hey-API / openapi-ts** | Automated TypeScript client generation from OpenAPI schema; validated in CI. |
| **Tooling & DX** | **uv** (Python) + **pnpm** (Node) | Ultra-fast package management with deterministic locks (`uv.lock`, `pnpm-lock.yaml`). |
| **Linting & Code Style** | **Ruff** (Python) + **Biome** (TypeScript) | Millisecond-level linting and formatting. |
| **DevOps** | **Docker Compose + Makefile** | Single-command local environment (`make dev`). |

---

## 🚀 Quickstart

```bash
# Clone the repository
git clone https://github.com/mavlevich/gigatemplate.git
cd gigatemplate

# Start local environment (Postgres + Backend + Frontend)
make dev
```

---

## 🗺 Roadmap (Vertical Slice First)

- [ ] **Phase 1: Working Foundation**
  - [x] Repository setup & renaming to `gigatemplate`
  - [ ] Monorepo structure (`backend/`, `frontend/`, `docker-compose.yml`, `Makefile`)
  - [ ] Backend skeleton with FastAPI + Pydantic v2 + uv + Ruff
  - [ ] Frontend skeleton with Vite + React + strict TypeScript + Biome
  - [ ] Single-command start (`make dev`)

- [ ] **Phase 2: First Vertical Slice (End-to-End Flow)**
  - [ ] Secure JWT authentication (access & refresh tokens, session lifecycle)
  - [ ] Domain entity CRUD (PostgreSQL + async SQLAlchemy + Alembic migrations)
  - [ ] Automated client generation via OpenAPI (`make codegen`)
  - [ ] UI integration with data display & mutations

- [ ] **Phase 3: Quality Gates & CI**
  - [ ] Automated checks: Ruff, Pyright, Biome, Vitest, Pytest
  - [ ] CI enforcement of generated client freshness (`git diff --exit-code`)
  - [ ] Security scanning: Gitleaks (pre-commit & CI), `uv audit`, `pnpm audit`

- [ ] **Phase 4: Maintenance & Code Hygiene**
  - [ ] Dependency updates (Renovate bot configuration with grouped PRs)
  - [ ] Dead code & dependency audit (Knip, deptry, vulture in advisory mode)

- [ ] **Phase 5: Lab & Benchmarks**
  - [ ] Benchmarks harness (`benchmarks/` directory)
  - [ ] Profiling suite: Pydantic v2 vs msgspec
  - [ ] High-volume data processing: Pandas vs Polars vs DuckDB

---

## 📄 License

MIT © [Evgenij Mavlevich](https://github.com/mavlevich)
