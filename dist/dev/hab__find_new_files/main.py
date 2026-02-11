import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import fsspec
import functions_framework
import requests
from google.cloud import secretmanager

from common.file_utilities import get_area_config
from common.path_utilities import get_area_path

secrets_client = secretmanager.SecretManagerServiceClient()

QUERY_DAYS_BUFFER = 7

TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
CDSE_STAC_URL = "https://stac.dataspace.copernicus.eu/v1/"
COLLECTION_ID = "sentinel-3-olci-2-wfr-ntc"

ODATA_ROOT_URL = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
ODATA_COLLECTION_NAME = "SENTINEL-3"
ODATA_PRODUCT_TYPE = "OL_2_WFR___"
ODATA_TIMELINESS_NTC = "NT"
ODATA_TIMELINESS_NRT = "NR"
ODATA_MAX_LIMIT = 1000


def format_odata_date(dt):
    # This ensures the format is exactly what CDSE OData expects
    return dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def get_odata_all_results(initial_url):
    all_products = []
    current_url = initial_url

    while current_url:
        print(f"Fetching: {current_url}")
        response = requests.get(current_url)
        response.raise_for_status()
        response = response.json()
        all_products.extend(response.get('value', []))
        current_url = response.get('@odata.nextLink')

    return all_products


def query_cdse_odata_api(bounding_box, query_start_date_utc: datetime, query_end_date_utc: datetime,
                         use_historical_collection: bool = False):
    lon1, lat1, lon2, lat2 = bounding_box

    points = [(lon1, lat1),
              (lon2, lat1),
              (lon2, lat2),
              (lon1, lat2),
              (lon1, lat1)]

    bounding_box_polygon = ", ".join([f"{lon} {lat}" for (lon, lat) in points])
    timeliness = ODATA_TIMELINESS_NTC if use_historical_collection else ODATA_TIMELINESS_NRT

    url = (ODATA_ROOT_URL + f"?$filter="
                            f"Collection/Name eq '{ODATA_COLLECTION_NAME}' "
                            f" and Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType' and att/Value eq '{ODATA_PRODUCT_TYPE}')"
                            f" and Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'timeliness' and att/Value eq '{timeliness}')"
                            f" and OData.CSC.Intersects(area=geography'SRID=4326;POLYGON(({bounding_box_polygon}))')"
                            f" and ContentDate/Start ge {format_odata_date(query_start_date_utc)}"
                            f" and ContentDate/Start le {format_odata_date(query_end_date_utc)}"
                            f"&$orderby=ContentDate/Start asc"
    # f"&$expand=Attributes"   # <-- This is useful for debugging the results, not useful in prod
                            f"&$top=1000")  # fastest way to get complete results in chunks of 1000, the maximum

    # if limit is not None:
    #    url += f"&$top={limit}"

    all_products = get_odata_all_results(url)

    converted_items = [
        {
            "file_id": f["Name"].replace(".SEN3", ""),
            # Odata includes this file extension but incompatible with file ID from original STAC work
            "url": f"https://download.dataspace.copernicus.eu/odata/v1/Products({f.get('Id')})/$value",
            "datetime": f.get('ContentDate', {}).get('Start')
        } for f in all_products]

    return converted_items


def possible_file_match_names(file_id):
    if "_NT_" in file_id:
        return [file_id, file_id.replace("_NT_", "_NR_")]
    elif "_NR_" in file_id:
        return [file_id, file_id.replace("_NR_", "_NT_")]
    else:
        raise Exception(f"File ID {file_id} not '_NR_' or '_NT_' - cannot authoritatively match.")


#  Original STAC based call - left here for reference - had missing data periods :(
# def query_cdse_stac_api(limit: int, bounding_box, query_start_date_utc: datetime, query_end_date_utc: datetime):
#
#     cdse_client = Client.open(CDSE_STAC_URL)
#
#     search_args = {
#         "collections": [COLLECTION_ID],
#         "datetime": f"{query_start_date_utc.isoformat()}/{query_end_date_utc.isoformat()}",
#         #"limit": limit,  # pystac-client will paginate
#         "max_items": limit,
#         "sortby": [{"field": "properties.datetime", "direction": "asc"}],
#         "bbox": bounding_box,
#     }
#
#     results = cdse_client.search(**search_args)
#
#     items =  list(results.get_items())
#     print(f"Found {len(items)} files in range")
#
#     converted_items = [
#         {
#             "file_id": f.id,
#             "url": f.assets["product"].get_absolute_href(),
#             "datetime": f.datetime.astimezone(timezone.utc).isoformat()
#         } for f in items]
#
#     return converted_items
#

def get_s3_fingerprint(file_id):
    sensing_start = file_id[25:40]
    abs_orbit = file_id[73:77]  # 4-digit orbit number

    return f"{sensing_start}_{abs_orbit}"


def search_area(area: str, limit: int, skip_already_acquired_files: bool, from_last_file_only: bool,
                use_historical_collection: bool = False):
    fs = fsspec.filesystem("gcs")

    area_config = get_area_config(area)

    bounding_box = area_config["bounding_box"]
    time_zone = ZoneInfo(area_config["time_zone"])
    detection_start_date_utc = datetime.fromisoformat(area_config["detection_start_date"]).replace(
        tzinfo=time_zone).astimezone(timezone.utc)
    detection_end_date_utc = datetime.fromisoformat(area_config["detection_end_date"]).replace(tzinfo=time_zone) if \
    area_config["detection_end_date"] is not None else None

    query_start_date_utc = detection_start_date_utc
    if from_last_file_only:

        # Best not to depend on files index - when initializign this doesn't exist, and manual operations eg. deleting last files can result in a mismatch
        # files_index = get_area_files_index(area)
        # query_start_date_utc = files_index["min_ts"].max() + timedelta(days=-QUERY_DAYS_BUFFER)

        all_existing_file_ids = sorted(
            list(set([x.split("/")[4] for x in fs.glob(get_area_path(area, "files/*/summary.json"))])))
        if len(all_existing_file_ids) > 0:
            start_ix = len("S3B_OL_2_WFR____")
            end_ix = start_ix + len("20240101T000756")
            min_tss = [x[start_ix:end_ix] for x in all_existing_file_ids]
            last_ts = max(min_tss)
            last_datetime_utc = datetime.strptime(last_ts, "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
            query_start_date_utc = last_datetime_utc + timedelta(days=-QUERY_DAYS_BUFFER)

    query_end_date_utc = datetime.now(timezone.utc)
    if detection_end_date_utc is not None and detection_end_date_utc < query_end_date_utc:
        query_end_date_utc = detection_end_date_utc

    print(
        f"Area {area} parameters: skip already acquired files={skip_already_acquired_files}, from_last_file_only={from_last_file_only}")
    print(f"Area {area} monitoring: {detection_start_date_utc} to {detection_end_date_utc}")
    print(f"Area {area} query period: {query_start_date_utc} to {query_end_date_utc}")

    # The limit and the query buffer have conflicting influence on the results
    # A small limit like 10 might result in all of the files found being in the query buffer days period - no new
    # So we increase the API query limit to account for this, then enforce the real limit at the end after filtering out already processed files

    # OLD CDSE STAC API CALL
    # raw_files = query_cdse_stac_api(limit + 50, bounding_box, query_start_date_utc, query_end_date_utc)

    raw_files = query_cdse_odata_api(bounding_box, query_start_date_utc, query_end_date_utc, use_historical_collection)

    files = [{
        "area": area,
        "file_id": f["file_id"],
        "url": f["url"],
        "datetime": f["datetime"]
    }
        for f in raw_files]

    if skip_already_acquired_files:

        # Much faster to preload all than try to do it one by one (when processing large number of new files)
        all_existing_file_ids = sorted(
            list(set([x.split("/")[4] for x in fs.glob(get_area_path(area, "files/*/summary.json"))])))

        def is_same_file(a, b):
            # Sensing Start Time (YYYYMMDDTHHMMSS) and Orbit number
            return a[25:40] == b[25:40] and a[73:77] == b[73:77]

        unseen_files = []
        for file in files:

            file_id = file["file_id"]
            if not any(
                    other_file_id for other_file_id in all_existing_file_ids if is_same_file(file_id, other_file_id)):
                unseen_files.append(file)

        files = unseen_files

    files = files[0:limit]

    for file in files:
        print(f"Including file: {file.get('file_id')}")

    print(f"Returning {len(files)} files for download")
    return files


@functions_framework.http
def run_job(request):
    os.environ["GSC_BUCKET"] = "bc-hab-monitoring-pipeline-bucket-dev"
    payload = request.get_json()
    area = payload["area"]
    limit = payload.get("limit", 100)
    skip_already_acquired_files = payload.get("skip_already_acquired_files", True)
    from_last_file_only = payload.get("from_last_file_only", True)

    # TODO: Removed just for testing purpose. Needs to be reinstated.
    print(payload)
    return payload, 200
    # results = search_area(
    #     area,
    #     limit,
    #     skip_already_acquired_files,
    #     from_last_file_only
    # )

    # return results, 200


'''
bluecarbon run find_new_files dev --port 8008
curl -X POST http://localhost:8009 \
  -H "Content-Type: application/json" \
  -d '{"area": "south-australia", "limit": 2, "skip_already_acquired_files": false, "from_last_file_only": false}'
'''
# For local testing
# if __name__ == "__main__":
#     os.environ["GSC_BUCKET"] = "bluecarbon-hab-monitoring-bucket"
#     new_files = search_area(
#         "south-australia",
#         100,
#         True,
#         True
#     )
#     print(new_files)
