from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
import yaml
from click import ClickException

if TYPE_CHECKING:
    from pathlib import Path

from bluecarbon.config import load_config, save_config


def test_load_config(tmp_project: Path) -> None:
    config = load_config()
    assert config["project_id"] == "test-project"
    assert config["environments"] == ["dev", "prod"]


def test_load_config_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ClickException, match="Config file not found"):
        load_config()


def test_save_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    data = {"project_id": "p", "region": "r", "bucket_prefix": "b", "environments": ["dev"]}
    save_config(data)
    loaded = yaml.safe_load((tmp_path / "bluecarbon.yaml").read_text())
    assert loaded == data
