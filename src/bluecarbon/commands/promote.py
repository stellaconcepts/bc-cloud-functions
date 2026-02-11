from __future__ import annotations

import ast
import shutil
from pathlib import Path

import click

from bluecarbon.config import load_config


def _find_common_imports(func_dir: Path) -> set[str]:
    """Scan all .py files in a function directory for 'from common.X import ...' usage."""
    modules: set[str] = set()
    for py_file in func_dir.rglob("*.py"):
        try:
            tree = ast.parse(py_file.read_text())
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("common."):
                # "common.file_utilities" -> "file_utilities.py"
                modules.add(node.module.split(".")[1] + ".py")
    return modules


@click.command()
@click.argument("func_name")
@click.argument("src_env")
@click.argument("dst_env")
def promote(func_name: str, src_env: str, dst_env: str) -> None:
    """Promote a Cloud Function from one environment to another."""
    config = load_config()
    envs: list[str] = config.get("environments", [])
    for e in (src_env, dst_env):
        if e not in envs:
            raise click.ClickException(f"Unknown environment '{e}'. Valid: {', '.join(envs)}")

    src = Path("dist") / src_env / func_name
    dst = Path("dist") / dst_env / func_name

    if not src.is_dir():
        raise click.ClickException(f"Source not found: {src}")

    if dst.exists():
        click.echo(f"Target {dst} already exists — it will be overwritten.")
        click.confirm("Continue?", abort=True)
        shutil.rmtree(dst)

    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dst)
    click.echo(f"Promoted {func_name}: {src_env} -> {dst_env}")

    # Check if the function uses common libraries
    common_imports = _find_common_imports(src)
    if not common_imports:
        return

    common_src = Path("common") / src_env
    if not common_src.is_dir():
        return

    click.echo(f"\nThis function uses the following common libraries from {src_env}:")
    for module in sorted(common_imports):
        click.echo(f"  - {module}")

    if click.confirm(f"\nPromote common libraries from {src_env} to {dst_env}?"):
        common_dst = Path("common") / dst_env
        common_dst.mkdir(parents=True, exist_ok=True)
        # Copy __init__.py and each used module
        init_src = common_src / "__init__.py"
        if init_src.exists():
            shutil.copy2(init_src, common_dst / "__init__.py")
        for module in sorted(common_imports):
            src_file = common_src / module
            if src_file.exists():
                shutil.copy2(src_file, common_dst / module)
                click.echo(f"  Copied {module}")
            else:
                click.echo(f"  Warning: {src_file} not found, skipping")
        click.echo(f"Common libraries promoted: {src_env} -> {dst_env}")
