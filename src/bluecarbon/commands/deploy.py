from __future__ import annotations

import hashlib
import subprocess

import click

from bluecarbon.commands.export import _export_function
from bluecarbon.config import load_config


@click.command()
@click.argument("func_name")
@click.argument("env")
def deploy(func_name: str, env: str) -> None:
    """Export, upload, and deploy a Cloud Function to GCP."""
    config = load_config()
    bucket_prefix: str = config["bucket_prefix"]
    project_id: str = config["project_id"]
    region: str = config["region"]
    bucket_name = f"{bucket_prefix}-{env}"
    gcp_func_name = f"{env}__{func_name}"

    # 1. Export the function as a zip (includes common libs)
    zip_path = _export_function(func_name, env)
    sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()[:12]
    object_name = f"{func_name}-{sha}.zip"

    # 2. Upload to GCS
    from google.cloud import storage  # noqa: TCH002

    client = storage.Client(project=project_id)
    bucket = client.bucket(bucket_name)
    if not bucket.exists():
        bucket = client.create_bucket(bucket_name, location=region)
        click.echo(f"Created bucket {bucket_name}")

    blob = bucket.blob(object_name)
    blob.upload_from_filename(str(zip_path))
    gcs_uri = f"gs://{bucket_name}/{object_name}"
    click.echo(f"Uploaded {gcs_uri}")

    # 3. Deploy the function using gcloud
    click.echo(f"Deploying {gcp_func_name} ...")
    subprocess.run(
        [
            "gcloud", "functions", "deploy", gcp_func_name,
            "--gen2",
            f"--source={gcs_uri}",
            "--runtime=python313",
            "--entry-point=run_job",
            "--trigger-http",
            "--no-allow-unauthenticated",
            f"--region={region}",
            f"--project={project_id}",
        ],
        check=True,
    )
    click.echo(f"Deployed {gcp_func_name} in {region}")

    # 4. Clean up the zip from GCS
    blob.delete()
    click.echo(f"Cleaned up {gcs_uri}")
