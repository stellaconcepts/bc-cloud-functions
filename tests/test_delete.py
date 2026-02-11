from __future__ import annotations

from typing import TYPE_CHECKING

from bluecarbon.cli import cli

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner


def test_delete_confirmed(runner: CliRunner, tmp_project: Path) -> None:
    func_dir = tmp_project / "dist" / "dev" / "to-delete"
    func_dir.mkdir()
    (func_dir / "main.py").write_text("# placeholder")

    result = runner.invoke(cli, ["delete", "to-delete", "dev"], input="y\n")
    assert result.exit_code == 0
    assert "Deleted" in result.output
    assert not func_dir.exists()


def test_delete_aborted(runner: CliRunner, tmp_project: Path) -> None:
    func_dir = tmp_project / "dist" / "dev" / "keep-me"
    func_dir.mkdir()

    result = runner.invoke(cli, ["delete", "keep-me", "dev"], input="n\n")
    assert result.exit_code != 0
    assert func_dir.exists()


def test_delete_not_found(runner: CliRunner, tmp_project: Path) -> None:
    result = runner.invoke(cli, ["delete", "nope", "dev"])
    assert result.exit_code != 0
    assert "not found" in result.output
