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

```text
copier.yml     questions: profile, project name, package name, description, author
template/      files of the projects to be created
scripts/       creates an example project of each profile for tests and the audit
tests/         creates projects, checks and updates them, and breaks them on purpose
```

All profiles share one directory `template/`. `_exclude` in `copier.yml` lists the files that a
profile does not get, and shared files have conditions inside. `backend-api` contains everything
from `python-cli`, so a project can go from the second to the first. The way back is refused,
because Copier would delete files that the project has built on.

`benchmarks/` comes later. It will have its own dependencies and will not be copied into
created projects.

The template repository is not a runnable application. Its CI creates projects and runs
their checks. `template/scripts/audit.py`, `template/tests/no_skips.py` and the Ruff rules are
used by both the template and the projects, so there is one copy of each.

## Layout of a created project

A Python project starts with one package in `src/`, the
[src layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)
described in the Python Packaging User Guide. Directories `apps/` and `packages/` appear
only when a project has several runnable applications.

The template does not contain `uv.lock`. The first `make setup` creates it, and the project
commits it. Later runs use the locked versions and stop when the file is out of date.

`tests/example-projects/` has a lock file of an example project for each profile. The tests
install them and the audit checks them, so both see the same versions. `make lock` updates them.

## Layout of an API

| File | Responsibility |
|---|---|
| `api.py` | Builds the application. Does not know which server runs it |
| `server.py` | Runs it with Granian. The only file that knows the server |
| `middleware.py` | Request ID, time limit, last resort for errors, one log line for every request |
| `errors.py` | One format for errors, and tracebacks without values for the log |
| `health.py` | Example router |

Three limits have to grow in this order: the request (30 s), the shutdown of the server (40 s) and
the shutdown of the container (45 s). Otherwise a deployment cuts off requests that were still
allowed to run. The settings check the first two.

Granian is the only server, so projects do not start with one and move to another. If it has to
be replaced, only `server.py`, the dependency and the test of the server change.

## CI

The job `ci` is the only one to require in branch protection. It runs even when another job
fails, and accepts nothing but success from every other job.

A pull request is tested on Linux. Tests on macOS run after the merge, once a week and when CI
is started by hand. GitHub has too few free Macs and cancels jobs that wait too long, which says
nothing about the code. On `main` such a job is red too, start it again.

The dependency audit runs in a pull request only when a file that affects dependencies has
changed. A weekly run covers new advisories. The audit reads `uv.lock` itself, because the
file covers every supported system and an export covers only the current one.

## Dependency updates

Dependabot updates packages, GitHub Actions and Git hooks once a week, in this repository and
in created projects. It does not read `template/pyproject.toml.jinja` and the example lock files.
The first one has only lower bounds, so a new project gets the newest versions anyway. `make
upgrade` refreshes the lock files, and the weekly run tests and audits the newest versions.

Dependabot runs its own version of uv, so `required-version` must not be higher. The version is
recorded in `tests/test_dependabot.py`. The version of uv in the workflows is changed by hand.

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
| `python-cli` | uv, Ruff, ty, pytest, Hypothesis, vulture, deptry, Typer, settings, logging | Available |
| `backend-api` | `python-cli` plus FastAPI, Granian, a Docker image | Available |
| Database for `backend-api` | PostgreSQL, SQLAlchemy, Alembic | Next |
| `data-research` | `python-cli` plus DuckDB, Parquet and statistics | Planned |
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
- The tests update a project from the first release and between two test versions.
