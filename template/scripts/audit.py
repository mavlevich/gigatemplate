"""Check every package in a uv.lock file for known vulnerabilities.

The lock file covers all supported systems and can hold several versions of one package.
An export for the current system would miss some of them, so this script reads the file
itself, and then confirms that pip-audit checked exactly the same packages.
"""

import argparse
import json
import subprocess
import sys
import tempfile
import tomllib
from collections import defaultdict
from pathlib import Path


class AuditError(Exception):
    """The audit could not check every package."""


def locked_packages(lock: Path) -> set[tuple[str, str]]:
    """Return names and versions of all packages except the project itself."""
    packages: set[tuple[str, str]] = set()
    for package in tomllib.loads(lock.read_text(encoding="utf-8"))["package"]:
        source = package["source"]
        if source.get("editable") == "." or source.get("virtual") == ".":
            continue
        if source.get("registry") != "https://pypi.org/simple":
            raise AuditError(f"{package['name']} is not from PyPI and cannot be checked: {source}")
        packages.add((package["name"], package["version"]))
    if not packages:
        raise AuditError(f"{lock} contains no packages")
    return packages


def split_versions(packages: set[tuple[str, str]]) -> list[list[tuple[str, str]]]:
    """Split packages into groups where each name appears once, as pip-audit requires."""
    groups: defaultdict[int, list[tuple[str, str]]] = defaultdict(list)
    seen: defaultdict[str, int] = defaultdict(int)
    for name, version in sorted(packages):
        groups[seen[name]].append((name, version))
        seen[name] += 1
    return list(groups.values())


def run_pip_audit(packages: list[tuple[str, str]]) -> list[dict[str, object]]:
    with tempfile.TemporaryDirectory() as directory:
        requirements = Path(directory) / "requirements.txt"
        requirements.write_text("".join(f"{name}=={version}\n" for name, version in packages))
        command = [sys.executable, "-m", "pip_audit", "--requirement", str(requirements)]
        options = ["--no-deps", "--disable-pip", "--format", "json", "--progress-spinner", "off"]
        result = subprocess.run(  # noqa: S603 (fixed command, no shell)
            [*command, *options], capture_output=True, text=True, check=False
        )
    # pip-audit returns 0 without vulnerabilities and 1 with them, but also 1 for some errors.
    # The report counts only if it exists and agrees with the exit code.
    try:
        dependencies = json.loads(result.stdout)["dependencies"]
        found = any(item.get("vulns") for item in dependencies)
    except json.JSONDecodeError, KeyError:
        raise AuditError(f"pip-audit failed:\n{result.stderr}") from None
    if result.returncode != int(found):
        raise AuditError(
            f"pip-audit returned {result.returncode}, but its report "
            f"{'has' if found else 'has no'} vulnerabilities:\n{result.stderr}"
        )
    return dependencies


def audit(lock: Path) -> list[str]:
    """Return a line for each vulnerability. Raise AuditError if a package was not checked."""
    expected = locked_packages(lock)
    checked: set[tuple[str, str]] = set()
    problems: set[str] = set()
    for group in split_versions(expected):
        for item in run_pip_audit(group):
            name = str(item["name"])
            if "skip_reason" in item:
                raise AuditError(f"pip-audit skipped {name}: {item['skip_reason']}")
            checked.add((name, str(item["version"])))
            vulns = item["vulns"]
            if not isinstance(vulns, list):
                raise AuditError(f"unexpected pip-audit output for {name}")
            problems |= {
                f"{name} {item['version']}: {vuln['id']}, "
                f"fixed in {', '.join(vuln['fix_versions']) or 'no release yet'}"
                for vuln in vulns
            }
    if checked != expected:
        raise AuditError(f"packages checked and locked differ: {sorted(checked ^ expected)}")
    print(f"{lock}: checked {len(checked)} packages, found {len(problems)} vulnerabilities")
    return sorted(problems)


def is_needed(base: str, paths: list[str]) -> bool:
    """Tell whether one of the paths changed since base. An unknown base means yes."""
    result = subprocess.run(  # noqa: S603 (fixed command, no shell)
        ["git", "diff", "--quiet", f"{base}...HEAD", "--", *paths],  # noqa: S607 (git from PATH)
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode != 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("locks", nargs="*", type=Path, help="uv.lock files to check")
    parser.add_argument("--changed-since", metavar="REVISION")
    parser.add_argument("--paths", nargs="+", default=[], help="files that affect dependencies")
    arguments = parser.parse_args()
    if arguments.changed_since is not None:
        needed = is_needed(arguments.changed_since, arguments.paths)
        print("needed" if needed else "not needed")
        return 0
    if not arguments.locks:
        parser.error("name at least one uv.lock file")
    try:
        problems = [problem for lock in arguments.locks for problem in audit(lock)]
    except AuditError as error:
        print(f"Audit is incomplete: {error}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
