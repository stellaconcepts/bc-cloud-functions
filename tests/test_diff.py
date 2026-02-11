from __future__ import annotations

from typing import TYPE_CHECKING

from bluecarbon.cli import cli

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner


def test_diff_shows_changes(runner: CliRunner, tmp_project: Path) -> None:
    for env, body in [("dev", "# dev version\n"), ("prod", "# prod version\n")]:
        d = tmp_project / "dist" / env / "my-func"
        d.mkdir(parents=True, exist_ok=True)
        (d / "main.py").write_text(body)
        (d / "requirements.txt").write_text("functions-framework==3.*\n")

    result = runner.invoke(cli, ["diff", "my-func", "dev", "prod"])
    assert result.exit_code == 0
    assert "dev version" in result.output
    assert "prod version" in result.output


def test_diff_identical(runner: CliRunner, tmp_project: Path) -> None:
    for env in ("dev", "prod"):
        d = tmp_project / "dist" / env / "my-func"
        d.mkdir(parents=True, exist_ok=True)
        (d / "main.py").write_text("same\n")

    result = runner.invoke(cli, ["diff", "my-func", "dev", "prod"])
    assert result.exit_code == 0
    assert "No differences" in result.output


def test_diff_missing_env(runner: CliRunner, tmp_project: Path) -> None:
    result = runner.invoke(cli, ["diff", "my-func", "dev", "prod"])
    assert result.exit_code != 0
    assert "not found" in result.output
