from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
import yaml
from click.testing import CliRunner

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def tmp_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Create a minimal project layout and chdir into it."""
    monkeypatch.chdir(tmp_path)

    config = {
        "project_id": "test-project",
        "region": "us-central1",
        "bucket_prefix": "test-artifacts",
        "environments": ["dev", "prod"],
    }
    (tmp_path / "bluecarbon.yaml").write_text(yaml.dump(config))
    (tmp_path / "dist" / "dev").mkdir(parents=True)
    (tmp_path / "dist" / "prod").mkdir(parents=True)
    for env in ("dev", "prod"):
        common_env = tmp_path / "common" / env
        common_env.mkdir(parents=True)
        (common_env / "__init__.py").write_text("")
        (common_env / "helpers.py").write_text("def greet() -> str:\n    return 'hello'\n")
    return tmp_path
