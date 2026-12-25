# GigaTemplate

A Python-first template for starting new projects. Python is the main ecosystem.
Other languages are optional and are added only when a project needs them.

GigaTemplate has two purposes:

1. Create a project from a small profile and keep it up to date as the template improves.
2. Compare libraries on reproducible workloads before adopting them (Benchmark Lab).

## Status

The repository contains only documentation. There is no working template yet. The
`make` targets print "Not implemented yet", and `backend/` and `frontend/` are empty.
The next pull request replaces them with a working foundation.

| Part | Status |
|---|---|
| Strategy, architecture and engineering rules | Available |
| Profile `python-cli` | Next |
| Profile `data-research` | Next |
| Python API | Planned |
| TypeScript backend | Planned |
| Web | Planned |
| AI | Planned |
| SaaS | Planned |
| Benchmark Lab | Planned |
| Go | Optional |
| Rust | Optional |

[ARCHITECTURE.md](ARCHITECTURE.md#profiles-and-directions) defines each status and lists
what every part contains.

## How projects will use it

This starts working with release `v0.1.0`:

1. Create a project with [Copier](https://copier.readthedocs.io/) and choose a profile.
2. Develop it in its own repository.
3. Apply a newer template version with a Copier update, reviewed as a normal pull request.

A created project is not a fork. It has its own Git history and its own lockfile.

## Roadmap

1. Strategy and engineering rules.
2. Working Python foundation with the first two profiles, released as `v0.1.0`.
3. Further profiles and Benchmark Lab, one small pull request at a time.

The order after `v0.1.0` depends on what real projects need first.

## Documents

- [ARCHITECTURE.md](ARCHITECTURE.md): structure, profiles and boundaries.
- [AGENTS.md](AGENTS.md): engineering rules.
- [ADR 0001](docs/adr/0001-template-strategy.md): why Python-first, profiles and Copier.

## License

MIT © [Evgenij Mavlevich](https://github.com/mavlevich)
