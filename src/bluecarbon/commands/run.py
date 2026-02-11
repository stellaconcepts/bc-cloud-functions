from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import click


@click.command()
@click.argument("func_name")
@click.argument("env")
@click.option("--port", default=8080, help="Port for the local server.")
def run(func_name: str, env: str, port: int) -> None:
    """Run a Cloud Function locally using functions-framework."""
    func_dir = Path("dist") / env / func_name
    if not func_dir.is_dir():
        raise click.ClickException(f"Function not found: {func_dir}")

    main_py = func_dir / "main.py"
    if not main_py.exists():
        raise click.ClickException(f"main.py not found in {func_dir}")

    pythonpath_parts: list[str] = []

    req_file = func_dir / "requirements.txt"
    if req_file.exists():
        deps_dir = tempfile.mkdtemp()
        click.echo(f"Installing dependencies from {req_file} ...")
        subprocess.run(
            ["uv", "pip", "install", "--target", deps_dir, "-r", str(req_file)],
            check=True,
        )
        pythonpath_parts.append(deps_dir)

    common_dir = Path("common") / env
    if common_dir.is_dir():
        common_tmp = tempfile.mkdtemp()
        symlink = Path(common_tmp) / "common"
        symlink.symlink_to(common_dir.resolve())
        pythonpath_parts.append(common_tmp)
        click.echo(f"Common libraries ({env}) available via 'from common import ...'")

    env_vars = {**os.environ}
    if pythonpath_parts:
        existing = env_vars.get("PYTHONPATH", "")
        parts = [*pythonpath_parts, existing] if existing else pythonpath_parts
        env_vars["PYTHONPATH"] = os.pathsep.join(parts)

    click.echo(f"Starting {func_name} ({env}) on http://localhost:{port} (press Ctrl+C to stop)")
    subprocess.run(
        [
            "functions-framework",
            f"--source={main_py}",
            "--target=run_job",
            f"--port={port}",
        ],
        env=env_vars,
        check=True,
    )



