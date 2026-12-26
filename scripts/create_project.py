"""Create an example project of each profile and keep its lock file up to date.

The lock files in tests/example-projects are those that the tests install and the audit
checks. Run this script after a change of dependencies in the template.
"""

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import copier

TEMPLATE = Path(__file__).resolve().parents[1]
EXAMPLE_LOCKS = {
    profile: TEMPLATE / "tests" / "example-projects" / profile / "uv.lock"
    for profile in ("python-cli", "backend-api")
}

ANSWERS = {
    "project_name": "example-tool",
    "description": "An example command line tool.",
    "author_name": "Example Author",
    "author_email": "",
}


def create_project(
    destination: Path,
    template: Path = TEMPLATE,
    answers: dict[str, str] | None = None,
    vcs_ref: str = "HEAD",
) -> Path:
    copier.run_copy(
        str(template),
        destination,
        data=ANSWERS | (answers or {}),
        defaults=True,
        quiet=True,
        vcs_ref=vcs_ref,
    )
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upgrade", action="store_true", help="use the newest versions")
    upgrade = ["--upgrade"] if parser.parse_args().upgrade else []
    for profile, lock in EXAMPLE_LOCKS.items():
        with tempfile.TemporaryDirectory() as directory:
            project = create_project(Path(directory) / "project", answers={"profile": profile})
            if lock.exists():
                shutil.copy(lock, project)
            subprocess.run(["uv", "lock", *upgrade], cwd=project, check=True)  # noqa: S603, S607 (uv from PATH)
            lock.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(project / "uv.lock", lock)


if __name__ == "__main__":
    main()
