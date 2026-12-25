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
copier.yml     questions: project name, package name, description, author
template/      files of the projects to be created
scripts/       creates an example project for tests and the audit
tests/         creates projects, checks and updates them, and breaks them on purpose
```

There is one profile now, so Copier does not ask for it. The question arrives with the second
profile.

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

`tests/example-project/uv.lock` is the lock file of an example project. The tests install it and
the audit checks it, so both see the same versions. `make lock` updates it.

## CI

The job `ci` is the only one to require in branch protection. It runs even when another job
fails, and accepts nothing but success from every other job.

The dependency audit runs in a pull request only when a file that affects dependencies has
changed. A weekly run covers new advisories. The audit reads `uv.lock` itself, because the
file covers every supported system and an export covers only the current one.

## Dependency updates

Dependabot updates packages, GitHub Actions and Git hooks once a week, in this repository and
in created projects. It does not read `template/pyproject.toml.jinja` and the example lock file.
The first one has only lower bounds, so a new project gets the newest versions anyway. `make
upgrade` refreshes the second one, and the weekly run tests and audits the newest versions.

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
