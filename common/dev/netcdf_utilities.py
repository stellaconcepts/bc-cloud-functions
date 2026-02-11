import xarray as xr

def save_netcdf_ds(ds: xr.Dataset, filename: str) -> None:
    """Save a dataset as a NetCDF4 file with maximum variable compression."""
    ds.to_netcdf(
        filename,
        encoding={v: {"zlib": True, "complevel": 9} for v in ds.data_vars},
        engine="netcdf4"
    )
