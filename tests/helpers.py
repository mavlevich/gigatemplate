"""Shared helpers for tests that run commands in created projects."""

import os
import subprocess
from pathlib import Path

import pytest
from create_project import EXAMPLE_LOCKS

ROOT = Path(__file__).resolve().parents[1]

# Without this mark a test gets a project with the profile python-cli.
every_profile = pytest.mark.parametrize("locked_project", EXAMPLE_LOCKS, indirect=True)

# Everything else stays out, including tokens and settings of the outer uv run and Git.
INHERITED_VARIABLES = {
    "CURL_CA_BUNDLE",
    "HOME",
    "LANG",
    "LC_ALL",
    "PATH",
    "PRE_COMMIT_HOME",
    "REQUESTS_CA_BUNDLE",
    "SSL_CERT_FILE",
    "TMPDIR",
    "UV_CACHE_DIR",
    "UV_PYTHON_INSTALL_DIR",
    "UV_SYSTEM_CERTS",
    "XDG_CACHE_HOME",
    "XDG_DATA_HOME",
}
PROXY_VARIABLES = {"ALL_PROXY", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY"}


def clean_environment() -> dict[str, str]:
    environment = {
        name: value
        for name, value in os.environ.items()
        if name in INHERITED_VARIABLES or name.upper() in PROXY_VARIABLES
    }
    return environment | {
        "GIT_AUTHOR_NAME": "Example Author",
        "GIT_AUTHOR_EMAIL": "author@example.com",
        "GIT_COMMITTER_NAME": "Example Author",
        "GIT_COMMITTER_EMAIL": "author@example.com",
    }


def run(*command: str, cwd: Path) -> tuple[int, str]:
    """Run a command and return its exit code with stdout and stderr together."""
    result = subprocess.run(  # noqa: S603 (commands come from the tests)
        command,
        cwd=cwd,
        env=clean_environment(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    return result.returncode, result.stdout


def run_ok(*command: str, cwd: Path) -> str:
    code, output = run(*command, cwd=cwd)
    assert code == 0, output
    return output


def commit_all(repository: Path, message: str = "chore: save state") -> None:
    if not (repository / ".git").exists():
        run_ok("git", "init", "--quiet", "--initial-branch=work", cwd=repository)
    run_ok("git", "add", "--all", cwd=repository)
    run_ok(
        "git",
        "commit",
        "--quiet",
        "--allow-empty",
        "--no-verify",
        "--message",
        message,
        cwd=repository,
    )


def copy_template(destination: Path) -> Path:
    """Copy tracked and new files of this repository, without ignored ones."""
    files = run_ok("git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", cwd=ROOT)
    for name in filter(None, files.split("\0")):
        source = ROOT / name
        if source.is_file():
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
            target.chmod(source.stat().st_mode)
    return destination
