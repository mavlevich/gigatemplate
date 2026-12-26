"""Check what the workflow files promise."""

import re
from pathlib import Path

import pytest
import yaml
from create_project import EXAMPLE_LOCKS
from helpers import ROOT, run_ok

WORKFLOWS = [*ROOT.glob(".github/workflows/*"), *ROOT.glob("template/.github/workflows/*")]
MAIN_WORKFLOWS = [path for path in WORKFLOWS if path.name == "ci.yml"]


def test_actions_are_pinned_and_equal() -> None:
    versions: dict[str, set[str]] = {}
    for path in WORKFLOWS:
        for line in path.read_text(encoding="utf-8").splitlines():
            if "uses:" not in line:
                continue
            match = re.fullmatch(r"\s*- uses: ([\w./-]+)@([0-9a-f]{40} # v\d+\.\d+\.\d+)", line)
            assert match, f"{path}: pin the action by full commit SHA: {line}"
            versions.setdefault(match[1], set()).add(match[2])

    assert versions
    assert all(len(found) == 1 for found in versions.values()), versions


@pytest.mark.parametrize("path", MAIN_WORKFLOWS, ids=lambda path: str(path.relative_to(ROOT)))
def test_final_job_waits_for_every_other_job(path: Path) -> None:
    jobs = yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]

    assert set(jobs["ci"]["needs"]) == set(jobs) - {"ci"}


def test_only_pull_requests_skip_macos() -> None:
    path = ROOT / ".github" / "workflows" / "ci.yml"
    jobs = yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]
    linux, both = '["ubuntu-24.04"]', '["ubuntu-24.04", "macos-26"]'

    assert jobs["template"]["strategy"]["matrix"]["os"] == (
        f"${{{{ fromJSON(github.event_name == 'pull_request' && '{linux}' || '{both}') }}}}"
    )
    assert "macos" not in str([job["runs-on"] for job in jobs.values()])


@pytest.mark.parametrize("path", MAIN_WORKFLOWS, ids=lambda path: str(path.relative_to(ROOT)))
def test_one_commit_in_a_pull_request_runs_once(path: Path) -> None:
    # The YAML parser reads the key "on" as true.
    events = yaml.safe_load(path.read_text(encoding="utf-8"))[True]

    assert events == {
        "push": {"branches": ["main"]},
        "pull_request": None,
        "workflow_dispatch": None,
    }


def test_project_with_a_dockerfile_has_to_check_the_image() -> None:
    path = ROOT / "template" / ".github" / "workflows" / "ci.yml"
    steps = yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]["check"]["steps"]

    assert steps[-1] == {
        "if": "hashFiles('Dockerfile') != ''",
        "run": "uv run --locked python scripts/check_image.py",
    }


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: str(path.relative_to(ROOT)))
def test_stuck_job_stops(path: Path) -> None:
    jobs = yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]

    assert {name: job.get("timeout-minutes") for name, job in jobs.items()} == dict.fromkeys(
        jobs, 15
    )


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: str(path.relative_to(ROOT)))
def test_token_can_only_read(path: Path) -> None:
    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))

    assert workflow["permissions"] == {"contents": "read"}
    assert not any("permissions" in job for job in workflow["jobs"].values())


@pytest.mark.parametrize("path", MAIN_WORKFLOWS, ids=lambda path: str(path.relative_to(ROOT)))
def test_files_that_trigger_the_audit_exist(path: Path, locked_project: Path) -> None:
    """A renamed file would silently stop triggering the audit."""
    root = locked_project if "template" in path.relative_to(ROOT).parts else ROOT
    steps = yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]["dependencies"]["steps"]
    names = steps[-1]["run"].split("--paths", 1)[1].split(")", 1)[0].replace("\\\n", " ").split()

    assert "uv.lock" in names
    assert [name for name in names if not (root / name).exists()] == []


def test_hooks_are_the_same_in_new_projects() -> None:
    name = ".pre-commit-config.yaml"

    assert (ROOT / name).read_bytes() == (ROOT / "template" / name).read_bytes()


def test_audit_checks_the_versions_that_the_tests_install() -> None:
    command = run_ok("make", "--dry-run", "audit", cwd=ROOT)

    names = command.split("audit.py", 1)[1].split()
    checked = {path for name in names for path in ROOT.glob(name)}
    assert checked == {ROOT / "uv.lock", *EXAMPLE_LOCKS.values()}
