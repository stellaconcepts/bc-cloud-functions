from dataclasses import dataclass
import json
import numpy as np
import xarray as xr
from pyproj import Geod
from rasterio.features import shapes, geometry_mask
from rasterio.transform import from_bounds
from scipy.ndimage import binary_opening, binary_closing, generate_binary_structure
from scipy.signal import convolve2d
from shapely.geometry import shape as shp_shape

from common.file_utilities import local_copy
from common.path_utilities import get_area_path

TEMPORAL_SMOOTHING_PRE_WINDOW_SIZE = 3   # days
SPATIAL_SMOOTHING_KERNEL_SIZE = 5   # pixels
BINARY_CLEAN_ITERATIONS = 2  # for review
MIN_THRESHOLD = 4.0  # from manual review
MIN_AREA_REQUIRED_KM2 = 20.0  # Guess
WGS84_GEOD = Geod(ellps="WGS84")


@dataclass
class DetectionEvent:
    centroid: dict
    bounding_box: dict
    polygon: dict
    area_km2: float
    p50_intensity: float
    p90_intensity: float
    p95_intensity: float
    p99_intensity: float


def get_transform(area: str):
    with local_copy(get_area_path(area, "rbd-mean-std.nc")) as lf, xr.open_dataset(lf) as dist_ds:
        lon = dist_ds["lon"].values
        lat = dist_ds["lat"].values
        transform = from_bounds(
            west=lon.min(),
            south=lat.max(), # This is the max lat - because we need to invert the y axis
            east=lon.max(),
            north=lat.min(),  # This is the min lat - because we need to invert the y axis
            width=len(lon),
            height=len(lat)
        )
        return transform


def geodesic_area_km2(geom_shp) -> float:
    def poly_area_km2(poly):
        lon, lat = np.asarray(poly.exterior.coords.xy[0]), np.asarray(poly.exterior.coords.xy[1])
        area_m2, _ = WGS84_GEOD.polygon_area_perimeter(lon, lat)
        return abs(area_m2) / 1e6
    if geom_shp.geom_type == "Polygon":
        return poly_area_km2(geom_shp)
    elif geom_shp.geom_type == "MultiPolygon":
        return sum(poly_area_km2(p) for p in geom_shp.geoms)
    else:
        return 0.0


def mean_filter_ignore_nan(a, kernel_size):
    if kernel_size is None:
        return a

    a = np.asarray(a, dtype=float)
    k = np.ones((kernel_size, kernel_size), dtype=float)

    # sum over valid values
    sum_vals = convolve2d(np.nan_to_num(a, nan=0.0), k, mode="same", boundary="fill", fillvalue=0.0)
    # how many valid values contribute
    count_vals = convolve2d(np.isfinite(a).astype(float), k, mode="same", boundary="fill", fillvalue=0.0)

    out = sum_vals / np.where(count_vals == 0, np.nan, count_vals)
    return out


def extract_alerts_from_one_frame(area: str, frame: np.ndarray, *, transform=None) -> list[DetectionEvent]:

    if transform is None:
        transform = get_transform(area)

    mask = frame >= MIN_THRESHOLD

    structure = generate_binary_structure(2, 2)

    for iterations in range(BINARY_CLEAN_ITERATIONS):
        mask = binary_opening(mask, structure)
        mask = binary_closing(mask, structure)

    mask_u8 = mask.astype(np.uint8)

    result = []
    for geom_json, val in shapes(mask_u8, mask=(mask==1), transform=transform):
        if val != 1:
            continue
        g = shp_shape(geom_json)
        if g.is_empty:
            continue

        area_km2 = geodesic_area_km2(g)
        if area_km2 < MIN_AREA_REQUIRED_KM2:
            continue

        #mask_geom = geometry_mask([geom], invert=True, out_shape=frame.shape, transform=Affine.identity())
        pixmask = geometry_mask([geom_json], invert=True, out_shape=frame.shape, transform=transform)
        vals = frame[pixmask]
        if vals.size == 0 or np.all(~np.isfinite(vals)):
            continue

        p50 = float(np.nanpercentile(vals, 50))
        p90 = float(np.nanpercentile(vals, 90))
        p95 = float(np.nanpercentile(vals, 95))
        p99 = float(np.nanpercentile(vals, 99))
        minx, miny, maxx, maxy = g.bounds
        cx, cy = g.centroid.x, g.centroid.y

        event = DetectionEvent(
            centroid={"lon": cx, "lat": cy},
            bounding_box={"min_lon": minx, "min_lat": miny, "max_lon": maxx, "max_lat": maxy},
            polygon = geom_json,
            area_km2 = area_km2,
            p50_intensity = p50,
            p90_intensity = p90,
            p95_intensity = p95,
            p99_intensity = p99,
        )

        result.append(event)

    return result
