from __future__ import annotations

import shutil
from pathlib import Path

import click


@click.command()
@click.argument("func_name")
@click.argument("env")
def delete(func_name: str, env: str) -> None:
    """Delete a Cloud Function from dist/<env>/<func_name>/."""
    func_dir = Path("dist") / env / func_name
    if not func_dir.exists():
        raise click.ClickException(f"Function not found: {func_dir}")

    click.confirm(f"Delete {func_dir}?", abort=True)
    shutil.rmtree(func_dir)
    click.echo(f"Deleted {func_dir}")
