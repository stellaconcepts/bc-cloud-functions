from __future__ import annotations

from typing import TYPE_CHECKING

from bluecarbon.cli import cli

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner


def test_list_functions(runner: CliRunner, tmp_project: Path) -> None:
    (tmp_project / "dist" / "dev" / "func-a").mkdir()
    (tmp_project / "dist" / "dev" / "func-b").mkdir()
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "func-a" in result.output
    assert "func-b" in result.output


def test_list_with_env_filter(runner: CliRunner, tmp_project: Path) -> None:
    (tmp_project / "dist" / "dev" / "only-dev").mkdir()
    (tmp_project / "dist" / "prod" / "only-prod").mkdir()
    result = runner.invoke(cli, ["list", "--env", "dev"])
    assert "only-dev" in result.output
    assert "only-prod" not in result.output


def test_list_empty(runner: CliRunner, tmp_project: Path) -> None:
    result = runner.invoke(cli, ["list"])
    assert "No functions found" in result.output
