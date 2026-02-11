from __future__ import annotations

from typing import TYPE_CHECKING

from bluecarbon.cli import cli

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner


def test_create_happy_path(runner: CliRunner, tmp_project: Path) -> None:
    result = runner.invoke(cli, ["create", "my-func", "dev"])
    assert result.exit_code == 0
    assert "Created" in result.output

    func_dir = tmp_project / "dist" / "dev" / "my-func"
    assert (func_dir / "main.py").exists()
    assert (func_dir / "requirements.txt").exists()
    assert "my-func" in (func_dir / "main.py").read_text()


def test_create_already_exists(runner: CliRunner, tmp_project: Path) -> None:
    (tmp_project / "dist" / "dev" / "dup").mkdir()
    result = runner.invoke(cli, ["create", "dup", "dev"])
    assert result.exit_code != 0
    assert "already exists" in result.output


def test_create_invalid_env(runner: CliRunner, tmp_project: Path) -> None:
    result = runner.invoke(cli, ["create", "my-func", "staging"])
    assert result.exit_code != 0
    assert "Unknown environment" in result.output
