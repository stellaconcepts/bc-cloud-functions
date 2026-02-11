import json
from datetime import date

import fsspec
import numpy as np
import xarray as xr
from matplotlib import pyplot as plt
from matplotlib.figure import Figure
from matplotlib.patches import Polygon as MplPolygon
from rasterio.transform import array_bounds
from shapely.geometry import shape as shp_shape

from common.file_utilities import local_copy, local_upload
from common.hab_detection_utilities import get_transform
from common.path_utilities import get_area_date_path

CMAP="turbo"
VMIN=0
VMAX=10


def add_poly_to_axes(ax, geom, lw=1.2):
    """Draw a shapely Polygon or MultiPolygon on the axes."""

    def _draw_polygon(poly):
        # exterior ring
        x, y = poly.exterior.xy
        ext_xy = np.column_stack([x, y])
        ax.add_patch(MplPolygon(ext_xy, fill=False, linewidth=1.5, linestyle="solid", alpha=1.0, color="white"))
        # interior rings (holes)
        for ring in poly.interiors:
            xh, yh = ring.xy
            hole_xy = np.column_stack([xh, yh])
            ax.add_patch(MplPolygon(hole_xy, fill=False, linewidth=1.5, linestyle="solid", alpha=1.0, color="white"))

    if geom.geom_type == "Polygon":
        _draw_polygon(geom)
    elif geom.geom_type == "MultiPolygon":
        for p in geom.geoms:
            _draw_polygon(p)


def create_detection_image_figure(frame: np.ndarray, transform, hab_events: list[dict], heatmap_only: bool = False) -> Figure:
    H, W = frame.shape

    # 1) Compute lon/lat extent for imshow
    xmin, ymin, xmax, ymax = array_bounds(H, W, transform)
    extent = (xmin, xmax, ymin, ymax)

    fig, ax = plt.subplots(figsize=(20, 18), dpi=150)

    # 2) Plot the image in lon/lat space
    im = ax.imshow(frame,
                   cmap=CMAP,
                   vmin=VMIN,
                   vmax=VMAX,
                   extent=extent,
                   origin="upper",
                   interpolation="nearest",
                   aspect="equal")


    for event in hab_events:
        g = shp_shape(event["polygon"])  # GeoJSON -> shapely geom
        add_poly_to_axes(ax, g)

        cx, cy = event["centroid"]["lon"], event["centroid"]["lat"]
        ax.plot(cx, cy, marker="o", ms=2.5, color="white")

    if heatmap_only:
        ax.set_axis_off()  # Hide spines, ticks, and labels
        ax.margins(0)  # Remove any padding
    else:
        plt.colorbar(im, ax=ax, label="RBD anomaly")
        ax.set_xlabel("Longitude (°)")
        ax.set_ylabel("Latitude (°)")
        ax.set_title("HAB intensity map with detections")
        plt.tight_layout()

    ax.invert_yaxis()

    return fig
