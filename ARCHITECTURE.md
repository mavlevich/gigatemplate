# Architecture

This document describes the intended structure of GigaTemplate and marks what does not
exist yet. The reasons behind the main choices are in
[ADR 0001](docs/adr/0001-template-strategy.md). Engineering rules are in
[AGENTS.md](AGENTS.md).

## Principles

- APIs, data work and AI start in Python unless there is a stated reason to choose another
  language.
- A project starts with one package. A service is split out only when it needs its own
  release schedule, scaling or access rights.
- A project takes a small profile, so a small tool does not carry a web framework, a
  database or Docker.

## Repository layout

Today the repository holds documentation, a placeholder `Makefile`, and empty `backend/`
and `frontend/` directories. The next pull request removes the placeholders and adds:

```text
copier.yml     questions: project name, package name, profile
template/      files of the projects to be created
tests/         creates a project from each profile and checks it
```

`benchmarks/` comes later. It will have its own dependencies and will not be copied into
created projects.

The template repository is not a runnable application. Its CI has to create projects and
run their checks.

## Layout of a created project

A Python project starts with one package in `src/`, the
[src layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)
described in the Python Packaging User Guide. Directories `apps/` and `packages/` appear
only when a project has several runnable applications.

## Profiles and directions

| Status | Meaning |
|---|---|
| Available | Works now |
| Next | Scope of the next pull request |
| Planned | Intended direction, without a date or a fixed scope |
| Optional | Supported by the architecture, built only when a project needs it |

Tools marked as candidates are not chosen yet.

| Part | Contents | Status |
|---|---|---|
| `python-cli` | uv, Ruff, ty, pytest, Hypothesis, Typer, settings, logging | Next |
| `data-research` | `python-cli` plus DuckDB, Parquet and statistics | Next |
| Python API | FastAPI, PostgreSQL, Alembic | Planned |
| TypeScript backend | First alternative backend after Python. Candidates: ElysiaJS with Bun | Planned |
| Web | React and TypeScript. Candidates: Vite as the default, Rsbuild, Next.js for server rendering | Planned |
| AI | Shared parts for LLM features. Candidates: Pydantic AI for Python, Vercel AI SDK for TypeScript | Planned |
| SaaS | Common needs of hosted products. Scope is not defined yet | Planned |
| Benchmark Lab | Reproducible comparisons of libraries | Planned |
| Go | Network services. Candidate: Chi | Optional |
| Rust | Python extensions, candidates: PyO3 with Maturin. Services, candidate: Axum | Optional |

The table does not define an order. If a real project needs a shared AI module before a
second backend, the AI module comes first.

A new profile needs a real project or a stated learning goal. The issue or pull request
that adds it names the person who maintains it.

## Contracts between languages

- Each business rule has one authoritative implementation. Validating input again at
  another system boundary is allowed.
- With an ElysiaJS server and a TypeScript client, Eden can share types directly.
- With a FastAPI server, the client is generated from the OpenAPI schema.

## Boundaries

| Belongs to | Contents |
|---|---|
| Template | Build, checks, CI, settings, logging and other generic engineering parts |
| Product | Domain models, business rules, data sources and product configuration |
| Benchmark Lab | Experiments and their dependencies |

A project-specific abstraction moves into the template after its reuse has been
demonstrated. Generic infrastructure and approved profile foundations can be added
earlier when their purpose is concrete and documented.

## Versioning

- Template versions are Git tags, starting with `v0.1.0`.
- A created project records its template version and updates through its own pull request.
- Copier merges template changes with project changes where it can. Lines changed on both
  sides become conflicts that a person resolves.
- Before `v0.1.0`, updates are tested between two test versions. After that, they are
  tested from the previous release.
