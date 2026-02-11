from __future__ import annotations

from pathlib import Path

import click

from bluecarbon.config import load_config
from bluecarbon.templates import MAIN_PY_TEMPLATE, REQUIREMENTS_TXT_TEMPLATE

@click.command()
@click.argument("func_name")
@click.argument("env")
def create(func_name: str, env: str) -> None:
    """Scaffold a new Cloud Function in dist/<env>/<func_name>/."""
    config = load_config()
    envs: list[str] = config.get("environments", [])
    if env not in envs:
        raise click.ClickException(f"Unknown environment '{env}'. Valid: {', '.join(envs)}")

    func_dir = Path("dist") / env / func_name
    if func_dir.exists():
        raise click.ClickException(f"Function already exists: {func_dir}")

    func_dir.mkdir(parents=True)
    (func_dir / "main.py").write_text(MAIN_PY_TEMPLATE.format(func_name=func_name))
    (func_dir / "requirements.txt").write_text(REQUIREMENTS_TXT_TEMPLATE)
    (func_dir / "__init__.py").write_text(f'#{func_name} : {env} cloud function')
    click.echo(f"Created {func_dir}")
