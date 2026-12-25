import json
import subprocess
import sys
from pathlib import Path

import audit
import pytest
from helpers import commit_all, run_ok

LOCK = """
version = 1

[[package]]
name = "project"
version = "0.1.0"
source = { editable = "." }

[[package]]
name = "colorama"
version = "0.4.6"
source = { registry = "https://pypi.org/simple" }

[[package]]
name = "numpy"
version = "2.0.0"
source = { registry = "https://pypi.org/simple" }
resolution-markers = ["sys_platform == 'darwin'"]

[[package]]
name = "numpy"
version = "2.1.0"
source = { registry = "https://pypi.org/simple" }
resolution-markers = ["sys_platform != 'darwin'"]
"""


@pytest.fixture
def lock(tmp_path: Path) -> Path:
    path = tmp_path / "uv.lock"
    path.write_text(LOCK)
    return path


def checked(packages: list[tuple[str, str]]) -> list[dict[str, object]]:
    return [{"name": name, "version": version, "vulns": []} for name, version in packages]


def run_main(monkeypatch: pytest.MonkeyPatch, *arguments: str) -> int:
    monkeypatch.setattr(sys, "argv", ["audit.py", *arguments])
    return audit.main()


def test_packages_of_all_systems_are_checked(lock: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    groups: list[list[tuple[str, str]]] = []

    def fake(packages: list[tuple[str, str]]) -> list[dict[str, object]]:
        groups.append(packages)
        return checked(packages)

    monkeypatch.setattr(audit, "run_pip_audit", fake)

    assert run_main(monkeypatch, str(lock)) == 0
    assert groups == [[("colorama", "0.4.6"), ("numpy", "2.0.0")], [("numpy", "2.1.0")]]


def test_vulnerability_fails_the_audit(
    lock: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fake(packages: list[tuple[str, str]]) -> list[dict[str, object]]:
        result = checked(packages)
        result[-1]["vulns"] = [{"id": "PYSEC-0000-1", "fix_versions": ["9.9"]}]
        return result

    monkeypatch.setattr(audit, "run_pip_audit", fake)

    assert run_main(monkeypatch, str(lock)) == 1
    assert "numpy 2.1.0: PYSEC-0000-1, fixed in 9.9" in capsys.readouterr().err


def test_package_missing_from_the_result_fails_the_audit(
    lock: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(audit, "run_pip_audit", lambda packages: checked(packages[1:]))

    assert run_main(monkeypatch, str(lock)) == 2
    assert "colorama" in capsys.readouterr().err


def test_skipped_package_fails_the_audit(
    lock: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    skipped: list[dict[str, object]] = [{"name": "numpy", "skip_reason": "not found"}]
    monkeypatch.setattr(audit, "run_pip_audit", lambda _: skipped)

    assert run_main(monkeypatch, str(lock)) == 2
    assert "skipped numpy: not found" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("code", "vulnerable", "result"),
    [(0, False, 0), (1, True, 1), (0, True, 2), (1, False, 2), (2, False, 2), (-9, True, 2)],
)
def test_exit_code_of_pip_audit_must_match_its_report(
    code: int, vulnerable: bool, result: int, lock: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        lines = Path(command[command.index("--requirement") + 1]).read_text().splitlines()
        report = checked(
            [(name, version) for name, version in (line.split("==") for line in lines)]
        )
        if vulnerable:
            report[0]["vulns"] = [{"id": "PYSEC-0000-1", "fix_versions": []}]
        return subprocess.CompletedProcess(command, code, json.dumps({"dependencies": report}), "")

    monkeypatch.setattr(subprocess, "run", fake)

    assert run_main(monkeypatch, str(lock)) == result


@pytest.mark.parametrize("output", ["", "Traceback", json.dumps({"error": "x"})])
def test_crash_of_pip_audit_fails_the_audit(
    output: str, lock: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    result = subprocess.CompletedProcess([], 1, stdout=output, stderr="no connection")
    monkeypatch.setattr(subprocess, "run", lambda *_, **__: result)

    assert run_main(monkeypatch, str(lock)) == 2
    assert "no connection" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("old", "new", "reason"),
    [
        ('registry = "https://pypi.org/simple"', 'git = "https://example.com/x"', "not from PyPI"),
        (LOCK[LOCK.index('[[package]]\nname = "colorama') :], "", "contains no packages"),
    ],
    ids=["other source", "empty"],
)
def test_lock_that_cannot_be_checked_fails_the_audit(
    old: str,
    new: str,
    reason: str,
    lock: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    lock.write_text(LOCK.replace(old, new))

    assert run_main(monkeypatch, str(lock)) == 2
    assert reason in capsys.readouterr().err


@pytest.mark.parametrize(
    ("changed", "base", "answer"),
    [
        ("uv.lock", "main", "needed\n"),
        ("README.md", "main", "not needed\n"),
        ("README.md", "unknown-revision", "needed\n"),
    ],
)
def test_audit_runs_when_dependencies_changed(
    changed: str,
    base: str,
    answer: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    for name in ("uv.lock", "README.md"):
        (tmp_path / name).write_text("old\n")
    commit_all(tmp_path)
    run_ok("git", "branch", "main", cwd=tmp_path)
    (tmp_path / changed).write_text("new\n")
    commit_all(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert run_main(monkeypatch, "--changed-since", base, "--paths", "uv.lock") == 0
    assert capsys.readouterr().out == answer
