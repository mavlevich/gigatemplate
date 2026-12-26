"""Build and run the Docker image of a new API."""

import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from helpers import run, run_ok

pytestmark = [
    pytest.mark.image,
    pytest.mark.parametrize("locked_project", ["backend-api"], indirect=True),
]

SLOW_ROUTE = """

@router.get("/slow")
async def slow() -> str:
    print("slow request started", flush=True)
    await asyncio.sleep(3)
    return "done"
"""


def test_image_starts_answers_and_stops(project: Path) -> None:
    output = run_ok("uv", "run", "--locked", "python", "scripts/check_image.py", cwd=project)

    assert '/health: 200 {"status":"ok"}' in output
    assert "Docker: healthy" in output


def test_image_with_root_is_rejected(project: Path) -> None:
    dockerfile = project / "Dockerfile"
    text = dockerfile.read_text(encoding="utf-8")
    assert "USER 10001:10001\n" in text
    dockerfile.write_text(text.replace("USER 10001:10001\n", ""), encoding="utf-8")

    code, output = run("uv", "run", "--locked", "python", "scripts/check_image.py", cwd=project)

    assert code != 0
    assert "The image runs as root." in output


def test_container_finishes_a_request_and_has_no_other_files(project: Path) -> None:
    health = project / "src" / "example_tool" / "health.py"
    text = health.read_text(encoding="utf-8")
    text = text.replace("from typing import", "import asyncio\nfrom typing import", 1)
    health.write_text(text + SLOW_ROUTE, encoding="utf-8")
    for name in (".env", "notes.txt", "src/example_tool/.env.local", "src/example_tool/key.pem"):
        (project / name).write_text("SECRET=1\n")
    image = run_ok("docker", "build", "--quiet", ".", cwd=project).splitlines()[-1]
    container = run_ok(
        *("docker", "run", "--detach", "--publish", "127.0.0.1::8000", image), cwd=project
    ).strip()
    try:
        files = run_ok("docker", "exec", container, "find", "/app", cwd=project)
        names = {Path(file).name for file in files.splitlines()}
        assert "health.py" in names
        assert names.isdisjoint({".env", ".env.local", "key.pem", "notes.txt", "_pytest"})

        address = run_ok("docker", "port", container, "8000/tcp", cwd=project).split()[0]
        wait_for_log(container, "Started worker", project)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with ThreadPoolExecutor() as threads:
            answer = threads.submit(opener.open, f"http://{address}/slow", timeout=20)
            wait_for_log(container, "slow request started", project)
            run_ok("docker", "stop", "--time", "45", container, cwd=project)

        assert answer.result().read() == b'"done"'
        state = ("docker", "inspect", "--format", "{{.State.ExitCode}}", container)
        assert run_ok(*state, cwd=project) == "0\n"
    finally:
        run_ok("docker", "rm", "--force", container, cwd=project)


def wait_for_log(container: str, text: str, project: Path) -> None:
    for _ in range(100):
        if text in run_ok("docker", "logs", container, cwd=project):
            return
        time.sleep(0.2)
    raise AssertionError(f"{text!r} is not in the log of the container")
