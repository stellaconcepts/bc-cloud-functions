from __future__ import annotations

from pathlib import Path

import click

from bluecarbon.config import load_config


@click.command("list")
@click.option("--env", default=None, help="Filter by environment.")
def list_functions(env: str | None) -> None:
    """List scaffolded Cloud Functions."""
    config = load_config()
    envs: list[str] = [env] if env else config.get("environments", [])
    dist = Path("dist")

    found = False
    for e in envs:
        env_dir = dist / e
        if not env_dir.is_dir():
            continue
        funcs = sorted(p.name for p in env_dir.iterdir() if p.is_dir())
        if funcs:
            found = True
            click.echo(f"\n{e}:")
            for f in funcs:
                click.echo(f"  {f}")

    if not found:
        click.echo("No functions found.")
