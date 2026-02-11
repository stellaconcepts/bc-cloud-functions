from __future__ import annotations

import difflib
from pathlib import Path

import click


@click.command()
@click.argument("func_name")
@click.argument("env_a")
@click.argument("env_b")
def diff(func_name: str, env_a: str, env_b: str) -> None:
    """Show a unified diff of a function between two environments."""
    dir_a = Path("dist") / env_a / func_name
    dir_b = Path("dist") / env_b / func_name

    for d in (dir_a, dir_b):
        if not d.is_dir():
            raise click.ClickException(f"Function not found: {d}")

    files = sorted({p.name for p in dir_a.iterdir()} | {p.name for p in dir_b.iterdir()})

    has_diff = False
    for name in files:
        a_lines = (dir_a / name).read_text().splitlines(keepends=True) if (dir_a / name).exists() else []
        b_lines = (dir_b / name).read_text().splitlines(keepends=True) if (dir_b / name).exists() else []
        result = list(difflib.unified_diff(a_lines, b_lines, fromfile=f"{env_a}/{name}", tofile=f"{env_b}/{name}"))
        if result:
            has_diff = True
            click.echo("".join(result))

    if not has_diff:
        click.echo("No differences found.")
