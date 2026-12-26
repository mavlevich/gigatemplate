"""Check what can be checked of Dependabot without GitHub."""

from pathlib import Path

import pytest
import yaml
from helpers import ROOT, every_profile, run_ok

# The version that Dependabot runs, see uv/helpers/requirements.txt in dependabot-core.
DEPENDABOT_UV = "0.13.7"

CONFIG = Path(".github/dependabot.yml")
EVERY_FILE = {
    "uv": ["uv.lock"],
    "github-actions": [".github/workflows/*"],
    "docker": ["Dockerfile*"],
    "pre-commit": [".pre-commit-config.yaml"],
}
# Dependabot looks for workflows in this directory when it gets the root of the repository.
WORKFLOWS = Path(".github/workflows")


def covered_files(root: Path) -> dict[str, set[Path]]:
    found: dict[str, set[Path]] = {}
    for update in yaml.safe_load((root / CONFIG).read_text(encoding="utf-8"))["updates"]:
        ecosystem = update["package-ecosystem"]
        assert ecosystem not in found, f"{ecosystem} is listed twice"
        found[ecosystem] = set()
        for name in update.get("directories") or [update["directory"]]:
            directory = root / name.removeprefix("/")
            if ecosystem == "github-actions" and name == "/":
                directory = root / WORKFLOWS
            pattern = "*" if ecosystem == "github-actions" else EVERY_FILE[ecosystem][0]
            files = set(directory.glob(pattern))
            assert files, f"{ecosystem} finds nothing in {name}"
            found[ecosystem] |= files
    return found


@every_profile
def test_dependabot_covers_a_new_project(locked_project: Path) -> None:
    expected = {
        ecosystem: files
        for ecosystem, patterns in EVERY_FILE.items()
        if (files := {path for pattern in patterns for path in locked_project.glob(pattern)})
    }

    assert covered_files(locked_project) == expected


def test_dependabot_covers_the_template() -> None:
    expected = {
        ecosystem: {
            path
            for pattern in patterns
            for path in [*ROOT.glob(pattern), *ROOT.glob(f"template/{pattern}")]
        }
        for ecosystem, patterns in EVERY_FILE.items()
    }

    assert covered_files(ROOT) == expected


@pytest.mark.parametrize("name", ["template", "project"])
def test_dependabot_accepts_the_lock(name: str, project: Path, template: Path) -> None:
    root = template if name == "template" else project

    run_ok("uvx", f"uv@{DEPENDABOT_UV}", "lock", "--check", cwd=root)
