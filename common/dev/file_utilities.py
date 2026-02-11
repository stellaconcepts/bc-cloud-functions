import json
import os
import shutil
import tempfile
from contextlib import contextmanager

from common.path_utilities import get_area_path


@contextmanager
def local_copy(remote_path, delete: bool = True):
    import fsspec
    print(f"Downloading temp local copy: {remote_path}")

    tf = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(remote_path)[1])
    local_path = tf.name
    tf.close()  # Close the handle immediately so we can write to it

    fs = fsspec.filesystem("gcs")
    try:

        with fs.open(remote_path, "rb") as source_stream:
            with open(local_path, "wb") as dest_file:
                shutil.copyfileobj(source_stream, dest_file)
        yield local_path
    finally:
        if delete and os.path.exists(local_path):
            os.remove(local_path)


@contextmanager
def local_upload(remote_path, delete: bool = True):
    import fsspec
    print(f"Preparing to upload temp local copy: {remote_path}")

    tf = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(remote_path)[1])
    local_path = tf.name
    tf.close()  # Close the handle immediately so we can write to it

    fs = fsspec.filesystem("gcs")
    try:

        yield local_path

        with open(local_path, "rb") as source_stream:
            with fs.open(remote_path, "wb") as dest_file:
                shutil.copyfileobj(source_stream, dest_file)
    finally:
        if delete and os.path.exists(local_path):
            os.remove(local_path)


def get_area_files_index(area: str):
    import pandas as pd
    import fsspec
    from .path_utilities import get_area_path

    fs = fsspec.filesystem("gs")
    path = get_area_path(area, "files-index.csv")
    if not fs.exists(path):
        return None

    with local_copy(path) as local_path:
        df = pd.read_csv(local_path, parse_dates=["min_ts", "max_ts"])
        df.sort_values("min_ts", inplace=True)
        df.reset_index(drop=True, inplace=True)
        return df


def get_area_config(area: str):
    with local_copy(get_area_path(area, "area-config.json")) as lf, open(lf, "r") as fp:
        area_config = json.load(fp)
        return area_config
