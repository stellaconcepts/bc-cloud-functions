from __future__ import annotations

from typing import TYPE_CHECKING

from bluecarbon.cli import cli

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner


def _scaffold(project: Path, func_name: str = "good-func", env: str = "dev") -> Path:
    func_dir = project / "dist" / env / func_name
    func_dir.mkdir(parents=True, exist_ok=True)
    (func_dir / "main.py").write_text("x = 1\n")
    (func_dir / "requirements.txt").write_text("functions-framework==3.*\n")
    return func_dir


def test_validate_ok(runner: CliRunner, tmp_project: Path) -> None:
    _scaffold(tmp_project)
    result = runner.invoke(cli, ["validate", "good-func", "dev"])
    assert result.exit_code == 0
    assert "OK" in result.output


def test_validate_missing_main(runner: CliRunner, tmp_project: Path) -> None:
    func_dir = _scaffold(tmp_project, "bad-func")
    (func_dir / "main.py").unlink()
    result = runner.invoke(cli, ["validate", "bad-func", "dev"])
    assert result.exit_code != 0
    assert "main.py is missing" in result.output


def test_validate_syntax_error(runner: CliRunner, tmp_project: Path) -> None:
    func_dir = _scaffold(tmp_project, "syntax-err")
    (func_dir / "main.py").write_text("def broken(\n")
    result = runner.invoke(cli, ["validate", "syntax-err", "dev"])
    assert result.exit_code != 0
    assert "syntax error" in result.output


def test_validate_not_found(runner: CliRunner, tmp_project: Path) -> None:
    result = runner.invoke(cli, ["validate", "ghost", "dev"])
    assert result.exit_code != 0
    assert "not found" in result.output
