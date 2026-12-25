# GigaTemplate

A Python-first template for starting new projects. Python is the main ecosystem.
Other languages are optional and are added only when a project needs them.

GigaTemplate has two purposes:

1. Create a project from a small profile and keep it up to date as the template improves.
2. Compare libraries on reproducible workloads before adopting them (Benchmark Lab).

## Status

The first profile, `python-cli`, works on macOS ARM64 and Linux AMD64. `v0.1.0` is
the first release.

| Part | Status |
|---|---|
| Strategy, architecture and engineering rules | Available |
| Profile `python-cli` | Available |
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

## Create a project

Requires Git, make and [uv](https://docs.astral.sh/uv/) 0.14 or newer.

```sh
uvx copier copy gh:mavlevich/gigatemplate my-tool
cd my-tool
git init
make setup
make check
```

The project gets a command line program, settings, logging, tests, Git hooks and CI. Its own
README explains the commands.

To apply a newer template version, commit your work, run `uvx copier update` in the project
and review the result as a normal pull request. Updates go from one tagged version to the next,
starting with `v0.1.0`.

A created project is not a fork. It has its own Git history and its own lockfile.

## Roadmap

1. Strategy and engineering rules. Done.
2. Profile `python-cli`, released as `v0.1.0`.
3. Profile `data-research`. It also adds the choice of a profile and tests an update from
   `v0.1.0`.
4. Further profiles and Benchmark Lab, one small pull request at a time.

The order after `v0.1.0` depends on what real projects need first.

## Work on the template

```sh
make setup
make check
```

`make check` runs `make lint`, `make test-template` and `make test-gates`. The last one breaks
a new project in many ways and expects its checks to fail. CI also runs the Git hooks on all
files, `make secrets` and, when dependencies change, `make audit`. `make help` lists all
commands.

## Documents

- [ARCHITECTURE.md](ARCHITECTURE.md): structure, profiles and boundaries.
- [AGENTS.md](AGENTS.md): engineering rules.
- [ADR 0001](docs/adr/0001-template-strategy.md): why Python-first, profiles and Copier.

## License

GigaTemplate is available under the [MIT license](LICENSE).

The files in `template/`, and the files that Copier creates from them, are available under
[MIT-0](LICENSES/MIT-0.txt) instead. A created project does not have to include a notice about
GigaTemplate and can have any license.

© [Evgenij Mavlevich](https://github.com/mavlevich)
