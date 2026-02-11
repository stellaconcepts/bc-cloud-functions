from __future__ import annotations

import ast
from pathlib import Path

import click


@click.command()
@click.argument("func_name")
@click.argument("env")
def validate(func_name: str, env: str) -> None:
    """Validate a Cloud Function's structure and syntax."""
    func_dir = Path("dist") / env / func_name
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
            errors.append(f"main.py has a syntax error: {exc}")

    if not (func_dir / "requirements.txt").exists():
        errors.append("requirements.txt is missing")

    if errors:
        for err in errors:
            click.echo(f"  FAIL  {err}", err=True)
        raise click.ClickException(f"Validation failed for {func_name} ({env})")

    click.echo(f"OK  {func_name} ({env})")
