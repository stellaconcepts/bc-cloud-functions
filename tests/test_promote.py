from __future__ import annotations

from typing import TYPE_CHECKING

from bluecarbon.cli import cli

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner


def _scaffold(project: Path, func_name: str, env: str) -> Path:
    func_dir = project / "dist" / env / func_name
    func_dir.mkdir(parents=True, exist_ok=True)
    (func_dir / "main.py").write_text(f"# {env}\n")
    (func_dir / "requirements.txt").write_text("functions-framework==3.*\n")
    return func_dir


def test_promote_new(runner: CliRunner, tmp_project: Path) -> None:
    _scaffold(tmp_project, "my-func", "dev")
    result = runner.invoke(cli, ["promote", "my-func", "dev", "prod"])
    assert result.exit_code == 0
    assert "Promoted" in result.output
    assert (tmp_project / "dist" / "prod" / "my-func" / "main.py").exists()


def test_promote_overwrite(runner: CliRunner, tmp_project: Path) -> None:
    _scaffold(tmp_project, "my-func", "dev")
    _scaffold(tmp_project, "my-func", "prod")
    result = runner.invoke(cli, ["promote", "my-func", "dev", "prod"], input="y\n")
    assert result.exit_code == 0
    content = (tmp_project / "dist" / "prod" / "my-func" / "main.py").read_text()
    assert "dev" in content  # overwritten with dev version


def test_promote_with_common_libs(runner: CliRunner, tmp_project: Path) -> None:
    func_dir = _scaffold(tmp_project, "my-func", "dev")
    (func_dir / "main.py").write_text("from common.helpers import greet\n")

    # Remove common/prod so we can verify only the used module gets copied
    import shutil

    shutil.rmtree(tmp_project / "common" / "prod")
    (tmp_project / "common" / "prod").mkdir()

    result = runner.invoke(cli, ["promote", "my-func", "dev", "prod"], input="y\n")
    assert result.exit_code == 0
    assert "helpers.py" in result.output
    assert "Common libraries promoted" in result.output
    assert (tmp_project / "common" / "prod" / "helpers.py").exists()
    assert (tmp_project / "common" / "prod" / "__init__.py").exists()


def test_promote_no_common_imports(runner: CliRunner, tmp_project: Path) -> None:
    _scaffold(tmp_project, "my-func", "dev")
    result = runner.invoke(cli, ["promote", "my-func", "dev", "prod"])
    assert result.exit_code == 0
    assert "common libraries" not in result.output.lower()


def test_promote_decline_common(runner: CliRunner, tmp_project: Path) -> None:
    func_dir = _scaffold(tmp_project, "my-func", "dev")
    (func_dir / "main.py").write_text("from common.helpers import greet\n")
    # Answer n to the common promote prompt
    result = runner.invoke(cli, ["promote", "my-func", "dev", "prod"], input="n\n")
    assert result.exit_code == 0
    assert "Promoted my-func" in result.output
    # common/prod should still have the original fixture files, not the declined ones
    assert not (tmp_project / "common" / "prod" / "helpers.py").read_text().startswith("from common")


def test_promote_source_missing(runner: CliRunner, tmp_project: Path) -> None:
    result = runner.invoke(cli, ["promote", "nope", "dev", "prod"])
    assert result.exit_code != 0
    assert "not found" in result.output
