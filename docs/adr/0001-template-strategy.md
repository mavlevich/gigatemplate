# ADR 0001: Template strategy

- Status: Proposed. Becomes Accepted when the repository owner merges it.
- Date: 2026-12-25

## Context

GigaTemplate should serve several future projects of different sizes. Some will be a
single Python package, others may combine an API, a web client and services in other
languages. Projects also need to receive template improvements after they are created.

The repository currently has no working code, so changing direction is cheap now and
expensive after the first projects depend on it.

## Decision

1. Python is the default language. TypeScript, Go and Rust are supported
   directions, added when a project needs them.
2. A project chooses a small profile. The first two are `python-cli` and
   `data-research`.
3. [Copier](https://copier.readthedocs.io/) creates projects and updates them.
4. Template versions are Git tags. The first release is `v0.1.0`.

## Alternatives

| Alternative | Why not |
|---|---|
| Fork, or a shared `upstream` remote | Simple for one project. With several projects and profiles, every project would merge files it does not use |
| GitHub template repository | Creates a project, but has no built-in way to bring later changes into it |
| Own project generator | More code to maintain, while Copier already covers creation and updates |
| One full scaffold | Every small project would have to remove a web framework, a database and Docker |
| Several equal backends from the start | Each one needs updates and tests, and no project uses them yet |

## Consequences

- Created projects do not share Git history with the template. They are not forks.
- The template itself cannot be run as an application. Its CI must create a project from
  each profile, run its checks and test updates.
- Updates need a clean Git state in the project and tagged template versions.
- Lines changed in both the template and the project need manual conflict resolution.
- Copier becomes a required tool for creating and updating projects.

## Evidence

Copier 9.19.2 was tried on a separate throwaway template with this structure, not on this
repository. Both profiles were created and passed their checks. An update between two
test versions merged a dependency change with a project change, and it left a conflict
marker on the one line that both sides had changed.

## When to revisit

- Template updates regularly need manual repair.
- Most new projects do not use Python as their main language.
- Copier is no longer maintained.
