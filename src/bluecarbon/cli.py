from __future__ import annotations

import click

from bluecarbon import __version__
from bluecarbon.config import DEFAULT_CONFIG, get_config_path, save_config


@click.group()
@click.version_option(version=__version__)
def cli() -> None:
    """BlueCarbon CLI — manage Google Cloud Functions for a data pipeline."""


@cli.command()
def init() -> None:
    """Initialize a new bluecarbon project (creates bluecarbon.yaml)."""
    path = get_config_path()
    if path.exists():
        raise click.ClickException(f"{path.name} already exists.")
    save_config(dict(DEFAULT_CONFIG), path)
    click.echo(f"Created {path.name}")


# --- register sub-commands ---------------------------------------------------

from bluecarbon.commands.create import create  # noqa: E402
from bluecarbon.commands.delete import delete  # noqa: E402
from bluecarbon.commands.deploy import deploy  # noqa: E402
from bluecarbon.commands.deps import deps  # noqa: E402
from bluecarbon.commands.diff import diff  # noqa: E402
from bluecarbon.commands.export import export, export_all  # noqa: E402
from bluecarbon.commands.list import list_functions  # noqa: E402
from bluecarbon.commands.promote import promote  # noqa: E402
from bluecarbon.commands.run import run  # noqa: E402
from bluecarbon.commands.validate import validate  # noqa: E402

cli.add_command(create)
cli.add_command(list_functions)
cli.add_command(delete)
cli.add_command(validate)
cli.add_command(promote)
cli.add_command(diff)
cli.add_command(export)
cli.add_command(export_all)
cli.add_command(deploy)
cli.add_command(run)
cli.add_command(deps)
