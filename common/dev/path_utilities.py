import os
from datetime import date, datetime


def get_area_path(area: str, subpath: str) -> str:
    return f"gs://{os.environ["GSC_BUCKET"]}/areas/{area}/{subpath}"

def get_area_file_path(area: str, file_id: str, subpath: str):
    return get_area_path(area, f"files/{file_id}/{subpath}")

def get_area_date_path(area: str, area_local_date: date, subpath: str):
    return get_area_path(area, f"dates/{area_local_date.isoformat()}/{subpath}")

def to_datetime(_date: date) -> datetime:
    return datetime.combine(_date, datetime.min.time())
