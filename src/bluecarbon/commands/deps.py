from __future__ import annotations

import subprocess
from pathlib import Path

import click


@click.group()
def deps() -> None:
    """Manage function dependencies."""


@deps.command()
@click.argument("package")
@click.argument("func_name")
@click.argument("env")
def add(package: str, func_name: str, env: str) -> None:
    """Add a package to a function's requirements.txt."""
    req_file = Path("dist") / env / func_name / "requirements.txt"
    if not req_file.exists():
        raise click.ClickException(f"requirements.txt not found: {req_file}")

    existing = req_file.read_text()
    if package in existing:
        click.echo(f"{package} already in requirements.txt")
        return

    with open(req_file, "a") as f:
        f.write(f"{package}\n")
    click.echo(f"Added {package} to {req_file}")


@deps.command()
@click.argument("func_name")
@click.argument("env")
def install(func_name: str, env: str) -> None:
    """Install a function's requirements.txt using uv."""
    req_file = Path("dist") / env / func_name / "requirements.txt"
    if not req_file.exists():
        raise click.ClickException(f"requirements.txt not found: {req_file}")

    click.echo(f"Installing dependencies for {func_name} ({env}) ...")
    subprocess.run(  # noqa: S603
        ["uv", "pip", "install", "-r", str(req_file)],
        check=True,
    )
