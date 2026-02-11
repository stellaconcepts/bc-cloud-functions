from __future__ import annotations

import zipfile
from typing import TYPE_CHECKING

from bluecarbon.cli import cli

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner


def _scaffold(project: Path, func_name: str = "my-func", env: str = "dev") -> Path:
    func_dir = project / "dist" / env / func_name
    func_dir.mkdir(parents=True, exist_ok=True)
    (func_dir / "main.py").write_text("x = 1\n")
    (func_dir / "requirements.txt").write_text("functions-framework==3.*\n")
    return func_dir


def test_export_creates_zip(runner: CliRunner, tmp_project: Path) -> None:
    _scaffold(tmp_project)
    result = runner.invoke(cli, ["export", "my-func", "dev"])
    assert result.exit_code == 0
    assert "Exported" in result.output

    zip_path = tmp_project / "build" / "dev" / "my-func.zip"
    assert zip_path.exists()

    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        assert "main.py" in names
        assert "requirements.txt" in names


def test_export_all(runner: CliRunner, tmp_project: Path) -> None:
    _scaffold(tmp_project, "func-a")
    _scaffold(tmp_project, "func-b")
    result = runner.invoke(cli, ["export-all", "dev"])
    assert result.exit_code == 0
    assert (tmp_project / "build" / "dev" / "func-a.zip").exists()
    assert (tmp_project / "build" / "dev" / "func-b.zip").exists()


def test_export_includes_common_libs(runner: CliRunner, tmp_project: Path) -> None:
    _scaffold(tmp_project)
    result = runner.invoke(cli, ["export", "my-func", "dev"])
    assert result.exit_code == 0

    zip_path = tmp_project / "build" / "dev" / "my-func.zip"
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        assert "common/__init__.py" in names
        assert "common/helpers.py" in names


def test_export_without_common_dir(runner: CliRunner, tmp_project: Path) -> None:
    _scaffold(tmp_project, env="prod")
    # Remove common/prod to simulate no common libs
    import shutil

    shutil.rmtree(tmp_project / "common" / "prod")
    result = runner.invoke(cli, ["export", "my-func", "prod"])
    assert result.exit_code == 0

    zip_path = tmp_project / "build" / "prod" / "my-func.zip"
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        assert "main.py" in names
        assert not any(n.startswith("common/") for n in names)


def test_export_validation_failure(runner: CliRunner, tmp_project: Path) -> None:
    func_dir = tmp_project / "dist" / "dev" / "bad"
    func_dir.mkdir(parents=True)
    # no main.py → validation should fail
    result = runner.invoke(cli, ["export", "bad", "dev"])
    assert result.exit_code != 0
