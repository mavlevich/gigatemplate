"""Build the Docker image, start it on another port, check its health and stop it. Needs Docker."""

import json
import subprocess
import sys
import time
import tomllib
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
# More than SHUTDOWN_TIMEOUT, so Docker does not kill the server before it has finished.
STOP_SECONDS = 45
# Not the default, so a port that is written into the image instead of the settings is found.
PORT = 8001


def docker(*arguments: str) -> str:
    result = subprocess.run(  # noqa: S603 (fixed command, no shell)
        ["docker", *arguments],  # noqa: S607 (docker from PATH)
        stdout=subprocess.PIPE,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def wait_for_health(container: str) -> None:
    address = docker("port", container, f"{PORT}/tcp").splitlines()[0]
    # A proxy from the environment must not get this request.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(60):
        try:
            with opener.open(f"http://{address}/health", timeout=2) as response:
                print(f"/health: {response.status} {response.read().decode()}")
                return
        except OSError:
            time.sleep(0.5)
    raise SystemExit("The server in the image does not answer.")


def wait_for_docker(container: str) -> None:
    """Wait until Docker itself calls the container healthy."""
    for _ in range(120):
        state = json.loads(docker("inspect", container))[0]["State"]
        if state["Health"]["Status"] == "healthy":
            print("Docker: healthy")
            return
        time.sleep(0.5)
    raise SystemExit(f"Docker calls the container unhealthy: {state['Health']['Log'][-1:]}")


def main() -> int:
    settings = tomllib.loads((PROJECT / "pyproject.toml").read_text(encoding="utf-8"))
    prefix = settings["tool"]["uv"]["build-backend"]["module-name"].upper()
    image = docker("build", "--quiet", str(PROJECT))
    user = json.loads(docker("image", "inspect", image))[0]["Config"].get("User", "")
    if user.split(":")[0] in {"", "0", "root"}:
        raise SystemExit("The image runs as root.")
    container = docker(
        *("run", "--detach", "--env", f"{prefix}_PORT={PORT}"),
        *("--publish", f"127.0.0.1::{PORT}", image),
    )
    try:
        wait_for_health(container)
        wait_for_docker(container)
        docker("stop", "--time", str(STOP_SECONDS), container)
        code = json.loads(docker("inspect", container))[0]["State"]["ExitCode"]
        if code != 0:
            raise SystemExit(f"The server stopped with code {code}.")
    except BaseException:
        subprocess.run(["docker", "logs", container], check=False)  # noqa: S603, S607 (as above)
        raise
    finally:
        docker("rm", "--force", container)
    print(f"{image}: starts, answers and stops")
    return 0


if __name__ == "__main__":
    sys.exit(main())
