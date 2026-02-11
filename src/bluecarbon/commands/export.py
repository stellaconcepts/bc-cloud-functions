from __future__ import annotations

import ast
import zipfile
from pathlib import Path

import click


def _validate_function(func_dir: Path) -> None:
    """Quick validation before export."""
    errors: list[str] = []
    if not func_dir.is_dir():
        raise click.ClickException(f"Function not found: {func_dir}")
    main_py = func_dir / "main.py"
    if not main_py.exists():
        errors.append("main.py is missing")
    else:
        try:
            ast.parse(main_py.read_text())
        except SyntaxError as exc:
            errors.append(f"main.py syntax error: {exc}")
    if not (func_dir / "requirements.txt").exists():
        errors.append("requirements.txt is missing")
    if errors:
        raise click.ClickException("Validation failed: " + "; ".join(errors))


def _export_function(func_name: str, env: str) -> Path:
    """Zip a function directory into build/<env>/<func_name>.zip and return the path."""
    func_dir = Path("dist") / env / func_name
    _validate_function(func_dir)

    build_dir = Path("build") / env
    build_dir.mkdir(parents=True, exist_ok=True)
    zip_path = build_dir / f"{func_name}.zip"

    common_dir = Path("common") / env

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in sorted(func_dir.rglob("*")):
            if file.is_file():
                zf.write(file, file.relative_to(func_dir))

        if common_dir.is_dir():
            for file in sorted(common_dir.rglob("*")):
                if file.is_file():
                    zf.write(file, Path("common") / file.relative_to(common_dir))

    return zip_path


@click.command()
@click.argument("func_name")
@click.argument("env")
def export(func_name: str, env: str) -> None:
    """Export a Cloud Function as a zip to build/<env>/<func_name>.zip."""
    zip_path = _export_function(func_name, env)
    click.echo(f"Exported {zip_path}")


@click.command("export-all")
@click.argument("env")
def export_all(env: str) -> None:
    """Export all Cloud Functions in an environment."""
    env_dir = Path("dist") / env
    if not env_dir.is_dir():
        raise click.ClickException(f"Environment directory not found: {env_dir}")

    funcs = sorted(p.name for p in env_dir.iterdir() if p.is_dir())
    if not funcs:
        click.echo(f"No functions in {env}.")
        return

    for func_name in funcs:
        zip_path = _export_function(func_name, env)
        click.echo(f"Exported {zip_path}")
