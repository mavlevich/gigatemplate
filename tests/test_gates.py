"""Break a project on purpose and expect its checks to fail for the right reason.

Each test names a part of the expected message. Without it a test would also pass when
the command fails for another reason, such as a missing network connection.
"""

import json
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml
from helpers import ROOT, commit_all, copy_template, run, run_ok

pytestmark = pytest.mark.gates

SOURCE = "src/example_tool/greeting.py"
TESTS = "tests/test_cli.py"
SETTINGS = "src/example_tool/settings.py"
LOGS = "src/example_tool/logs.py"


def append(name: str, text: str) -> Callable[[Path], None]:
    def change(project: Path) -> None:
        with (project / name).open("a", encoding="utf-8") as file:
            file.write(text)

    return change


def replace(name: str, old: str, new: str) -> Callable[[Path], None]:
    def change(project: Path) -> None:
        text = (project / name).read_text(encoding="utf-8")
        assert text.count(old) == 1, f"{old!r} must be in {name} once"
        (project / name).write_text(text.replace(old, new), encoding="utf-8")

    return change


def create(name: str, text: str) -> Callable[[Path], None]:
    def change(project: Path) -> None:
        (project / name).write_text(text, encoding="utf-8")

    return change


def remove_tests(project: Path) -> None:
    for path in (project / "tests").glob("test_*.py"):
        path.unlink()


def remove_sources(project: Path) -> None:
    shutil.rmtree(project / "src")


def remove_lock(project: Path) -> None:
    (project / "uv.lock").unlink()


def add_dependency(name: str) -> Callable[[Path], None]:
    def change(project: Path) -> None:
        replace("pyproject.toml", "\ndependencies = [\n", f'\ndependencies = [\n    "{name}",\n')(
            project
        )
        run_ok("uv", "lock", cwd=project)

    return change


def use_module(name: str) -> Callable[[Path], None]:
    return create(
        "src/example_tool/__init__.py", f"import {name}\n\nprint({name})  # noqa: T201 (test)\n"
    )


def use_only_in_tests(project: Path) -> None:
    append(SOURCE, "\n\ndef forgotten() -> int:\n    return 1\n")(project)
    create(
        "tests/test_forgotten.py",
        "from example_tool.greeting import forgotten\n\n\n"
        "def test_forgotten() -> None:\n    assert forgotten() == 1\n",
    )(project)


TYPE_ERROR = '\n\nNUMBER: int = "text"\n'
SKIP_POLICY = "skipped or xfailed tests are not allowed"

BROKEN_PROJECTS = {
    "format": (append(SOURCE, "\n\nNUMBER   = 1\n"), "would be reformatted"),
    "lint": (create("src/example_tool/extra.py", "import os\n"), "F401"),
    "date without time zone": (
        create(
            "src/example_tool/clock.py",
            "from datetime import datetime\n\nNOW = datetime.now()\n",
        ),
        "DTZ005",
    ),
    "type error in src": (append(SOURCE, TYPE_ERROR), "invalid-assignment"),
    "type error in tests": (append(TESTS, TYPE_ERROR), "invalid-assignment"),
    "type error in scripts": (create("scripts/extra.py", TYPE_ERROR[2:]), "invalid-assignment"),
    "noqa without a code": (append(SOURCE, "\n\nNUMBER = 1  # noqa\n"), "PGH004"),
    "type ignore without a code": (
        append(SOURCE, '\n\nNUMBER: int = "text"  # type: ignore\n'),
        "PGH003",
    ),
    "ty ignore without a code": (
        append(SOURCE, '\n\nNUMBER: int = "text"  # ty: ignore\n'),
        "blanket-ignore-comment",
    ),
    "unused function": (
        append(SOURCE, "\n\ndef forgotten() -> int:\n    return 1\n"),
        "unused function 'forgotten'",
    ),
    "function that only tests use": (use_only_in_tests, "unused function 'forgotten'"),
    "unused dependency": (
        add_dependency("packaging"),
        "'packaging' defined as a dependency but not used",
    ),
    "undeclared dependency": (
        use_module("rich"),
        "'rich' imported but it is a transitive dependency",
    ),
    "development dependency in src": (
        use_module("hypothesis"),
        "'hypothesis' imported but declared as a dev dependency",
    ),
    "unknown vulture setting": (
        replace("pyproject.toml", 'paths = ["src"]', 'pths = ["src"]'),
        "Unknown configuration key: pths",
    ),
    "vulture without files": (
        replace("pyproject.toml", 'paths = ["src"]', 'paths = ["src"]\nexclude = ["*.py"]'),
        "vulture has read no files",
    ),
    # Without the ignored rule deptry reports every dependency as unused.
    "deptry without files": (
        append("pyproject.toml", '\n[tool.deptry]\nextend_exclude = [".*"]\nignore = ["DEP002"]\n'),
        "deptry has read no files",
    ),
    "failing test": (
        append(TESTS, '\n\ndef test_x() -> None:\n    assert greet("") == ""\n'),
        "FAILED tests/test_cli.py::test_x",
    ),
    "skipped test": (
        append(TESTS, '\n\ndef test_skip() -> None:\n    pytest.skip("no reason")\n'),
        SKIP_POLICY,
    ),
    "skipped module": (
        create("tests/test_x.py", 'import pytest\n\npytest.skip("x", allow_module_level=True)\n'),
        SKIP_POLICY,
    ),
    "expected failure": (
        append(
            TESTS,
            '\n\n@pytest.mark.xfail(reason="later")\n'
            'def test_xfail() -> None:\n    assert not greet("")\n',
        ),
        SKIP_POLICY,
    ),
    "expected failure inside a test": (
        append(TESTS, '\n\ndef test_xfail() -> None:\n    pytest.xfail("later")\n'),
        SKIP_POLICY,
    ),
    "no tests": (remove_tests, "no tests ran"),
    "no sources": (remove_sources, "Expected a Python module at"),
    "network connection": (
        create(
            "tests/test_net.py",
            "import socket\n\n\ndef test_net() -> None:\n"
            '    socket.create_connection(("127.0.0.1", 9))\n',
        ),
        "SocketBlockedError",
    ),
    "name lookup": (
        create(
            "tests/test_net.py",
            "import socket\n\n\ndef test_net() -> None:\n"
            '    socket.getaddrinfo("example.com", 443)\n',
        ),
        "SocketBlockedError",
    ),
    "changed dependency, old lock": (
        replace("pyproject.toml", '"typer>=0.29"', '"typer>=0.29,<1"'),
        "needs to be updated",
    ),
    "missing lock": (remove_lock, "Unable to find lockfile"),
    "unknown Ruff setting": (append("ruff.toml", "\n[lnt]\nselect = []\n"), "unknown field"),
    "unknown pytest setting": (
        replace("pyproject.toml", "strict = true", "strict = true\nstrct = true"),
        "Unknown config option",
    ),
    "unknown ty setting": (append("pyproject.toml", "\n[tool.ty.rles]\n"), "unknown field"),
    "values in settings errors": (
        replace(SETTINGS, "({type(error).__name__})", "({error})"),
        "FAILED tests/test_settings.py::test_invalid_secret_is_not_in_the_error",
    ),
    "names from the input in settings errors": (
        replace(SETTINGS, "unknown setting, known: {', '.join(fields)}", "unknown setting {name}"),
        "FAILED tests/test_settings.py::test_secret_in_a_setting_name_is_not_in_the_error",
    ),
    "errors with their text in logs": (
        replace(LOGS, "yield type(error).__name__", "yield repr(error)"),
        "FAILED tests/test_logs.py::test_secrets_are_not_logged",
    ),
}


@pytest.mark.parametrize("name", BROKEN_PROJECTS)
def test_check_fails(name: str, project: Path) -> None:
    change, reason = BROKEN_PROJECTS[name]
    change(project)

    code, output = run("make", "check", cwd=project)

    assert code != 0, output
    assert reason in output, output


HEALTH = "src/example_tool/health.py"
ERRORS = "src/example_tool/errors.py"
MIDDLEWARE = "src/example_tool/middleware.py"
SERVER = "src/example_tool/server.py"
FAILED_API = "FAILED tests/test_api.py::"
FAILED_SERVER = "FAILED tests/test_server.py::"

BROKEN_APIS = {
    "changed API, old schema": (
        replace(HEALTH, 'Literal["ok"]', 'Literal["ok", "busy"]'),
        FAILED_API + "test_openapi_schema_is_up_to_date",
    ),
    "unused function next to a route": (
        append(HEALTH, "\n\nasync def forgotten() -> int:\n    return 1\n"),
        "unused function 'forgotten'",
    ),
    "handler without async": (
        replace(HEALTH, "async def", "def"),
        FAILED_API + "test_handlers_are_async",
    ),
    "network connection": BROKEN_PROJECTS["network connection"],
    "input in the response": (
        replace(ERRORS, 'item["type"]', 'str(item["input"])'),
        FAILED_API + "test_errors_have_one_format[POST-/orders-422",
    ),
    "lost headers of an error": (
        replace(ERRORS, "problem_response(problem, error.headers)", "problem_response(problem)"),
        FAILED_API + "test_error_keeps_what_the_client_needs",
    ),
    "error text in the log": (
        replace(LOGS, "yield type(error).__name__", "yield repr(error)"),
        FAILED_API + "test_errors_have_one_format[GET-/fail-500",
    ),
    "error text in the log of the server": (
        replace(SERVER, '.partition("\\n")[0]', ""),
        FAILED_SERVER + "test_secret_stays_inside[/lost",
    ),
    "message with arguments in the log": (
        replace(
            SERVER,
            'r"Task exception was never retrieved',
            'r"Exception in callback.*|Task never',
        ),
        FAILED_SERVER + "test_secret_stays_inside[/callback",
    ),
    "error in a thread": (
        replace(
            SERVER,
            'log.error("thread failed", exc_info=failed.exc_value)',
            "log.error(str(failed.exc_value))",
        ),
        FAILED_SERVER + "test_secret_stays_inside[/thread",
    ),
    "error while the application is created": (
        replace(
            SERVER,
            'log.critical("application not created", exc_info=error)',
            "log.critical(str(error))",
        ),
        FAILED_SERVER + "test_secret_in_an_error_at_the_start_stays_inside",
    ),
    "key from the client in the response": (
        replace(ERRORS, "or part in known", "or part or known"),
        FAILED_API + "test_invented_key_is_not_in_the_response",
    ),
    "answer after the time limit": (
        replace(MIDDLEWARE, "                raise TimeoutError\n", "                pass\n"),
        FAILED_API + "test_errors_have_one_format[GET-/stubborn",
    ),
    "safe text from another logger": (
        replace(
            SERVER,
            '_SAFE_MESSAGES.get(record.name.partition(".")[0])',
            '_SAFE_MESSAGES.get("_granian")',
        ),
        FAILED_SERVER + "test_secret_stays_inside[/library",
    ),
    "text of another package in the log": (
        replace(SERVER, 'event["event"] = "message of another package"', "pass"),
        FAILED_SERVER + "test_secret_stays_inside[/library",
    ),
    "no time limit": (
        replace(MIDDLEWARE, "asyncio.timeout(self.request_timeout)", "asyncio.timeout(None)"),
        FAILED_API + "test_errors_have_one_format[GET-/slow-503",
    ),
    "requests cut off by the shutdown": (
        replace(SERVER, "workers_kill_timeout=settings.shutdown_timeout", "workers_kill_timeout=1"),
        FAILED_SERVER + "test_running_request_gets_an_answer_during_the_shutdown[60-503",
    ),
    "time limits in the wrong order": (
        replace(
            ".env.example", "EXAMPLE_TOOL_SHUTDOWN_TIMEOUT=40", "EXAMPLE_TOOL_SHUTDOWN_TIMEOUT=30"
        ),
        "the settings do not fit together",
    ),
}


@pytest.mark.parametrize("locked_project", ["backend-api"], indirect=True)
@pytest.mark.parametrize("name", BROKEN_APIS)
def test_check_of_an_api_fails(name: str, project: Path) -> None:
    change, reason = BROKEN_APIS[name]
    change(project)

    code, output = run("make", "check", cwd=project)

    assert code != 0, output
    assert reason in output, output


def make_fake_token() -> str:
    # Built here, so that the scan of this repository does not find it.
    return "gh" + "p_" + "J4hs8dKq2LxPz7VnR3tYw9BmC6fGa1EuT5Xo"


def hook(project: Path, *arguments: str) -> tuple[int, str]:
    return run("uv", "run", "--locked", "pre-commit", "run", *arguments, cwd=project)


@pytest.mark.parametrize(
    ("file_name", "text", "hook_id", "reason"),
    [
        ("notes.txt", "a\n<<<<<<< HEAD\nb\n", "check-merge-conflict", "Merge conflict string"),
        ("ruff.toml.rej", "x\n", "leftover-files", "Delete these files"),
        ("old.py.bak", "x\n", "leftover-files", "Delete these files"),
    ],
)
def test_hook_fails(file_name: str, text: str, hook_id: str, reason: str, project: Path) -> None:
    (project / file_name).write_text(text)
    commit_all(project)

    code, output = hook(project, hook_id, "--all-files")

    assert code != 0, output
    assert reason in output


def test_staged_secret_is_found(project: Path) -> None:
    commit_all(project)
    (project / "notes.txt").write_text(f"token = {make_fake_token()}\n")
    run_ok("git", "add", "--all", cwd=project)

    code, output = hook(project, "gitleaks")

    assert code != 0, output
    assert "leaks found: 1" in output


def test_secret_in_history_is_found_after_it_was_deleted(project: Path) -> None:
    commit_all(project)
    run_ok("make", "secrets", cwd=project)
    (project / "notes.txt").write_text(f"token = {make_fake_token()}\n")
    commit_all(project)
    (project / "notes.txt").unlink()
    commit_all(project)

    code, output = run("make", "secrets", cwd=project)

    assert code != 0, output
    assert "leaks found: 1" in output
    assert make_fake_token() not in output


def test_commit_message_without_a_type_is_rejected(project: Path) -> None:
    commit_all(project)
    message = project / "message.txt"
    message.write_text("update things\n")

    arguments = ("conventional-pre-commit", "--hook-stage", "commit-msg", "--commit-msg-filename")
    code, output = hook(project, *arguments, str(message))

    assert code != 0, output
    assert "Conventional Commit" in output


@pytest.mark.parametrize(
    "name", ["template/scripts/audit.py", "scripts/extra.py", "tests/extra.py"]
)
def test_type_error_in_the_template_itself_is_found(name: str, tmp_path: Path) -> None:
    repository = copy_template(tmp_path / "template")
    append(name, TYPE_ERROR if (repository / name).exists() else TYPE_ERROR[2:])(repository)

    code, output = run("make", "lint", cwd=repository)

    assert code != 0, output
    assert "invalid-assignment" in output, output


def test_unused_code_in_the_template_itself_is_found(tmp_path: Path) -> None:
    repository = copy_template(tmp_path / "template")
    append("scripts/create_project.py", "\n\ndef forgotten() -> int:\n    return 1\n")(repository)

    code, output = run("make", "lint", cwd=repository)

    assert code != 0, output
    assert "unused function 'forgotten'" in output, output


def test_vulture_without_files_in_the_template_itself_is_found(tmp_path: Path) -> None:
    repository = copy_template(tmp_path / "template")
    replace("pyproject.toml", "[tool.vulture]\n", '[tool.vulture]\nexclude = ["*.py"]\n')(
        repository
    )

    code, output = run("make", "lint", cwd=repository)

    assert code != 0, output
    assert "vulture has read no files" in output, output


@pytest.mark.parametrize("workflow", [".github", "template/.github"])
@pytest.mark.parametrize("result", ["success", "failure", "cancelled", "skipped", None])
def test_final_ci_job(workflow: str, result: str | None, tmp_path: Path) -> None:
    text = (ROOT / workflow / "workflows" / "ci.yml").read_text(encoding="utf-8")
    job = yaml.safe_load(text)["jobs"]["ci"]
    assert job["if"] == "always()"
    # One job has the result under test and the others succeed.
    needs = {name: {"result": "success"} for name in job["needs"]}
    needs["dependencies"]["result"] = result or ""
    script = tmp_path / "step.sh"
    script.write_text(job["steps"][0]["run"])

    code, _ = run(
        "env",
        f"NEEDS={json.dumps(needs if result else {})}",
        *("bash", "-e", str(script)),
        cwd=tmp_path,
    )

    assert (code == 0) == (result == "success")
