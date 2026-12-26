"""Create projects from the template, check them and update them."""

import re
import shutil
import tomllib
from pathlib import Path

import copier
import pytest
import yaml
from create_project import EXAMPLE_LOCKS, create_project
from helpers import ROOT, commit_all, every_profile, run, run_ok


@every_profile
def test_new_project_passes_its_checks(project: Path) -> None:
    run_ok("make", "check", cwd=project)


@every_profile
def test_new_project_passes_its_hooks(project: Path) -> None:
    commit_all(project)

    run_ok("uv", "run", "--locked", "pre-commit", "run", "--all-files", cwd=project)


@every_profile
def test_no_template_syntax_is_left(locked_project: Path) -> None:
    for path in locked_project.rglob("*"):
        assert "{{" not in path.name
        if path.is_file() and ".github" not in path.parts:
            assert "{{" not in path.read_text(encoding="utf-8"), path


@every_profile
def test_lock_belongs_to_the_current_template(project: Path) -> None:
    code, output = run("uv", "lock", "--check", cwd=project)

    assert code == 0, f"Run 'make lock' in the template.\n{output}"


def test_names_of_installed_packages_are_reserved(template: Path) -> None:
    questions = yaml.safe_load((template / "copier.yml").read_text(encoding="utf-8"))
    installed = {
        profile: {package["name"] for package in tomllib.loads(lock.read_text())["package"]}
        - {"example-tool"}
        for profile, lock in EXAMPLE_LOCKS.items()
    }
    names = set(questions["installed_packages"]["default"])
    api_names = set(questions["installed_api_packages"]["default"])

    assert installed["python-cli"] - names == set()
    assert installed["backend-api"] - names == api_names


@every_profile
def test_names_of_importable_modules_are_reserved(project: Path, template: Path) -> None:
    script = (
        "import sys; from importlib.metadata import packages_distributions as installed; "
        "print(*sys.stdlib_module_names, *installed())"
    )
    modules = set(
        run_ok("uv", "run", "--quiet", "--locked", "python", "-c", script, cwd=project).split()
    )
    names = {name for name in modules if re.fullmatch(r"[a-z][a-z0-9]*(_[a-z0-9]+)*", name)}
    questions = yaml.safe_load((template / "copier.yml").read_text(encoding="utf-8"))
    packages = {
        name.replace("-", "_")
        for question in ("installed_packages", "installed_api_packages")
        for name in questions[question]["default"]
    }

    assert {"requirements", "yaml", "random"} <= names
    assert names - {"example_tool"} - packages - set(questions["taken_modules"]["default"]) == set()


@pytest.mark.parametrize("profile", EXAMPLE_LOCKS)
@pytest.mark.parametrize("name", ["a", "a" * 40], ids=["shortest", "longest"])
def test_extreme_answers_pass_the_checks(
    name: str, profile: str, template: Path, tmp_path: Path
) -> None:
    answers = {
        "profile": profile,
        "project_name": name,
        "description": "Описание: 'кавычки', <теги> & эмодзи 🚀. " + "Long text. " * 20,
        "author_name": "O'Brien, Ёлка",
    }
    project = create_project(tmp_path / "project", template, answers)
    shutil.copy(EXAMPLE_LOCKS[profile], project)
    run_ok("uv", "lock", cwd=project)

    run_ok("make", "check", cwd=project)
    help_text = run_ok("uv", "run", name, "--help", cwd=project)

    assert "Описание" in help_text


@every_profile
def test_readme_quickstart_works(project: Path) -> None:
    lock = (project / "uv.lock").read_text(encoding="utf-8")
    (project / "uv.lock").unlink()
    # Resolve as of the newest file in the tested lock, so a new release cannot break this.
    newest = max(re.findall(r'upload-time = "([^"]+)"', lock))
    replace(project / "pyproject.toml", "[tool.uv]\n", f'[tool.uv]\nexclude-newer = "{newest}"\n')
    readme = (project / "README.md").read_text(encoding="utf-8")
    quickstart = readme.split("## Quickstart", 1)[1]
    commands = quickstart.split("```sh\n", 1)[1].split("```", 1)[0].splitlines()
    assert commands[0] == "git init"

    outputs = [run_ok(*command.split(), cwd=project) for command in commands]

    assert outputs[-1].endswith("Hello, Ada!\n")
    assert (project / "uv.lock").exists()
    for hook in ("pre-commit", "commit-msg"):
        assert (project / ".git" / "hooks" / hook).exists()


def test_setup_does_not_change_a_stale_lock(project: Path) -> None:
    run_ok("git", "init", "--quiet", cwd=project)
    lock = (project / "uv.lock").read_bytes()
    add_dependency(project / "pyproject.toml", "idna>=3")

    code, output = run("make", "setup", cwd=project)

    assert code != 0
    assert "needs to be updated" in output
    assert (project / "uv.lock").read_bytes() == lock


@every_profile
def test_oldest_allowed_uv_passes_the_checks(project: Path) -> None:
    text = (project / "pyproject.toml").read_text(encoding="utf-8")
    oldest = tomllib.loads(text)["tool"]["uv"]["required-version"].removeprefix(">=") + ".0"
    lock = (project / "uv.lock").read_bytes()
    run_ok("git", "init", "--quiet", cwd=project)

    # uvx puts this version of uv first in PATH, so make uses it.
    with_oldest = ("uvx", "--from", f"uv=={oldest}")
    version = run_ok(*with_oldest, "sh", "-c", "uv --version", cwd=project)
    for target in ("setup", "check", "lock"):
        run_ok(*with_oldest, "make", target, cwd=project)

    assert f"uv {oldest} " in version
    assert (project / "uv.lock").read_bytes() == lock


def test_wheel_works_without_the_source(project: Path, tmp_path: Path) -> None:
    run_ok("uv", "build", "--wheel", "--out-dir", str(tmp_path / "dist"), cwd=project)
    (wheel,) = (tmp_path / "dist").glob("*.whl")
    environment = tmp_path / "environment"
    run_ok("uv", "venv", "--python", "3.14", str(environment), cwd=tmp_path)
    python = environment / "bin" / "python"
    run_ok("uv", "pip", "install", "--python", str(python), str(wheel), cwd=tmp_path)

    output = run_ok(str(environment / "bin" / "example-tool"), "--version", cwd=tmp_path)

    assert output == "0.1.0\n"


def test_author_email_is_optional(template: Path, tmp_path: Path) -> None:
    answers = {"author_name": "Zoë Example", "author_email": "zoe@example.com"}
    project = create_project(tmp_path / "project", template, answers)

    metadata = tomllib.loads((project / "pyproject.toml").read_text(encoding="utf-8"))

    assert metadata["project"]["authors"] == [{"name": "Zoë Example", "email": "zoe@example.com"}]


@pytest.mark.parametrize(
    "answers",
    [
        {"project_name": "Bad Name"},
        {"project_name": "9lives"},
        {"project_name": "ends-"},
        {"package_name": "with-hyphen"},
        {"package_name": "class"},
        {"package_name": "typer"},
        {"package_name": "requirements"},
        {"package_name": "random"},
        {"package_name": "../outside"},
        {"description": 'has "quotes"'},
        {"author_name": ""},
        {"author_email": "not an address"},
        {"author_email": "a@example.com\n"},
        {"project_name": "name\n"},
        {"project_name": "typer"},
        {"project_name": "rich"},
        {"profile": "backend-api", "project_name": "starlette"},
        {"profile": "backend-api", "package_name": "granian"},
        {"project_name": "a" * 41},
        {"package_name": "name\n"},
        {"package_name": "a" * 41},
        {"description": "one\rtwo"},
        {"description": "one\x7ftwo"},
        {"author_name": "one\rtwo"},
        {"author_name": "one\x00two"},
    ],
    ids=ascii,
)
def test_invalid_answers_are_rejected(
    answers: dict[str, str], template: Path, tmp_path: Path
) -> None:
    name = list(answers)[-1]

    with pytest.raises(ValueError, match=re.escape(name)):
        create_project(tmp_path / "project", template, answers)

    assert not (tmp_path / "project").exists()


def test_package_name_made_from_the_project_name_is_checked(template: Path, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="package_name"):
        create_project(tmp_path / "project", template, {"project_name": "requirements"})

    answers = {"project_name": "requirements", "package_name": "own_requirements"}
    assert create_project(tmp_path / "project", template, answers).exists()


def add_dependency(pyproject: Path, requirement: str) -> None:
    text = pyproject.read_text(encoding="utf-8")
    changed = text.replace("dependencies = [\n", f'dependencies = [\n    "{requirement}",\n', 1)
    assert changed != text
    pyproject.write_text(changed, encoding="utf-8")


def replace(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, f"{old!r} must be in {path} once"
    path.write_text(text.replace(old, new), encoding="utf-8")


@pytest.fixture
def released(request: pytest.FixtureRequest, template: Path, tmp_path: Path) -> tuple[Path, Path]:
    """A template with a release and a committed project created from it."""
    profile = getattr(request, "param", "python-cli")
    repository = Path(shutil.copytree(template, tmp_path / "template"))
    commit_all(repository)
    run_ok("git", "tag", "v0.0.1", cwd=repository)
    project = tmp_path / "project"
    create_project(project, repository, {"profile": profile}, vcs_ref="v0.0.1")
    shutil.copy(EXAMPLE_LOCKS[profile], project)
    commit_all(project)
    return repository, project


def release(repository: Path, version: str) -> None:
    commit_all(repository)
    run_ok("git", "tag", version, cwd=repository)


def update(project: Path, **answers: str) -> None:
    copier.run_update(project, data=answers, defaults=True, overwrite=True, quiet=True)


@pytest.mark.parametrize("released", EXAMPLE_LOCKS, indirect=True)
def test_update_keeps_project_changes(released: tuple[Path, Path]) -> None:
    repository, project = released
    add_dependency(repository / "template" / "pyproject.toml.jinja", "idna>=3")
    release(repository, "v0.0.2")
    greeting = project / "src" / "example_tool" / "greeting.py"
    replace(greeting, "stranger", "friend")
    # The checks reject a dependency that the project does not use.
    (greeting.parent / "names.py").write_text('import idna\n\n__all__ = ["idna"]\n')
    commit_all(project)

    update(project)

    assert '"idna>=3"' in (project / "pyproject.toml").read_text(encoding="utf-8")
    assert "friend" in greeting.read_text(encoding="utf-8")
    code, output = run("make", "check", cwd=project)
    assert code != 0, "the old lock must not pass"
    assert "needs to be updated" in output
    run_ok("make", "lock", cwd=project)
    run_ok("make", "check", cwd=project)


def test_update_conflict_is_found_by_the_hook(released: tuple[Path, Path]) -> None:
    repository, project = released
    line = "line-length = 100"
    replace(repository / "template" / "ruff.toml", line, "line-length = 110")
    release(repository, "v0.0.2")
    replace(project / "ruff.toml", line, "line-length = 90")
    commit_all(project)

    update(project)

    run_ok("git", "add", "--all", cwd=project)
    code, output = run(
        *("uv", "run", "pre-commit", "run", "check-merge-conflict", "--all-files"), cwd=project
    )
    assert code != 0
    assert "Merge conflict string" in output


def test_command_line_tool_becomes_an_api(released: tuple[Path, Path]) -> None:
    repository, project = released
    release(repository, "v0.0.2")
    replace(project / "src" / "example_tool" / "greeting.py", "stranger", "friend")
    own_test = project / "tests" / "test_own.py"
    own_test.write_text("def test_own() -> None:\n    pass\n")
    commit_all(project)

    update(project, profile="backend-api")

    assert "friend" in (project / "src" / "example_tool" / "greeting.py").read_text()
    assert own_test.exists()
    assert (project / "src" / "example_tool" / "api.py").exists()
    run_ok("make", "lock", cwd=project)
    run_ok("make", "check", cwd=project)


@pytest.mark.parametrize("released", ["backend-api"], indirect=True)
def test_api_does_not_become_a_command_line_tool(released: tuple[Path, Path]) -> None:
    repository, project = released
    release(repository, "v0.0.2")

    with pytest.raises(ValueError, match="cannot go back to python-cli"):
        update(project, profile="python-cli")

    assert run_ok("git", "status", "--porcelain", cwd=project) == ""


def test_first_release_updates_to_this_version(template: Path, tmp_path: Path) -> None:
    repository = tmp_path / "template"
    run_ok("git", "clone", "--quiet", str(ROOT), str(repository), cwd=tmp_path)
    project = create_project(tmp_path / "project", repository, vcs_ref="v0.1.0")
    run_ok("uv", "lock", cwd=project)
    replace(project / "src" / "example_tool" / "greeting.py", "stranger", "friend")
    commit_all(project)
    run_ok("git", "rm", "--quiet", "-r", ".", cwd=repository)
    shutil.copytree(template, repository, dirs_exist_ok=True)
    release(repository, "v999.0.0")

    update(project)

    assert "v999.0.0" in (project / ".copier-answers.yml").read_text(encoding="utf-8")
    assert "friend" in (project / "src" / "example_tool" / "greeting.py").read_text()
    assert not (project / "Dockerfile").exists()
    run_ok("make", "lock", cwd=project)
    run_ok("make", "check", cwd=project)
