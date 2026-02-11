from __future__ import annotations

from pathlib import Path

import click
import yaml

CONFIG_FILENAME = "bluecarbon.yaml"

DEFAULT_CONFIG: dict[str, object] = {
    "project_id": "my-gcp-project",
    "region": "australia-southeast1",
    "bucket_prefix": "bc-cloud-function-builds",
    "environments": ["dev", "prod"],
}


def get_config_path() -> Path:
    """Return the path to bluecarbon.yaml in the current working directory."""
    return Path.cwd() / CONFIG_FILENAME


def load_config(path: Path | None = None) -> dict[str, object]:
    """Load and return the project config from bluecarbon.yaml."""
    path = path or get_config_path()
    if not path.exists():
        raise click.ClickException(f"Config file not found: {path}\nRun 'bluecarbon init' first.")
    with open(path) as f:
        return yaml.safe_load(f)


def save_config(data: dict[str, object], path: Path | None = None) -> None:
    """Write project config to bluecarbon.yaml."""
    path = path or get_config_path()
    with open(path, "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)
