import shutil
from pathlib import Path

import pytest
from create_project import EXAMPLE_LOCK, create_project
from helpers import copy_template

pytest_plugins = ["no_skips"]


@pytest.fixture(scope="session")
def template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The current files of the template, outside Git."""
    return copy_template(tmp_path_factory.mktemp("template"))


@pytest.fixture(scope="session")
def locked_project(template: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A new project with the lock file that the audit checks.

    Do not change it, use the project fixture instead.
    """
    project = create_project(tmp_path_factory.mktemp("created") / "project", template)
    shutil.copy(EXAMPLE_LOCK, project)
    return project


@pytest.fixture
def project(locked_project: Path, tmp_path: Path) -> Path:
    """A copy of the new project that a test may change."""
    return Path(shutil.copytree(locked_project, tmp_path / "project"))
