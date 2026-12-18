"""Experimental L1C source discovery and 10 m cube ingestion."""

from datetime import timezone
from pathlib import Path
from typing import Callable, Literal

import dask.array as da
import numpy as np
import pystac
import xarray as xr
import zarr
from eopf4ai.model import Grid
from eopf4ai.resources import load_packaged_product_profile
from eopf4ai.store import create_zarr_store, load_cube_profile
from pyproj import CRS
from pystac_client import Client
from zarr.codecs import BloscCodec, BytesCodec

from forge_links import __version__

CATALOG = "https://stac.core.eopf.eodc.eu"
PROFILE_VARIABLES = load_packaged_product_profile("sen2l1c")["variables"]
BANDS = tuple(variable["name"] for variable in PROFILE_VARIABLES)


def search_items(
    bbox: tuple[float, float, float, float],
    datetime: str | tuple[str, str],
    collection: str = "sentinel-2-l1c-zarr3",
) -> list[pystac.Item]:
    """Find source item metadata in the EOPF STAC catalog."""
    return list(
        Client.open(CATALOG)
        .search(collections=[collection], bbox=bbox, datetime=datetime)
        .items()
    )


# ToDo: replace once xarray-eopf is migrated to zarr v3, see related issue
# ToDo: https://github.com/EOHyperSphere/forge-links/issues/3
def synthetic_tile(item: pystac.Item) -> xr.Dataset:
    """Create lazy synthetic values on the 10 m grid described by a STAC Item."""
    properties = item.properties
    asset = item.assets["reflectance"].extra_fields
    bbox = properties["proj:bbox"]
    height, width = asset["proj:shape"]
    resolution = float(asset["gsd"])
    xmin, ymin, xmax, ymax = bbox
    if height <= 0 or width <= 0 or resolution != 10:
        raise ValueError(
            "The source tile must have a positive shape and 10 m resolution"
        )
    if not np.allclose(
        [xmax - xmin, ymax - ymin], [width * resolution, height * resolution]
    ):
        raise ValueError("STAC projected bounds, shape and resolution do not agree")
    crs = CRS.from_user_input(asset.get("proj:code", properties.get("proj:code")))
    x = xmin + (np.arange(width, dtype="float64") + 0.5) * resolution
    y = ymax - (np.arange(height, dtype="float64") + 0.5) * resolution
    variables = {
        band: (
            ("y", "x"),
            da.full(
                (height, width), 0.1 + i * 0.01, chunks=(1024, 1024), dtype="float32"
            ),
        )
        for i, band in enumerate(BANDS)
    }
    dataset = xr.Dataset(
        variables,
        coords={
            "x": x,
            "y": y,
            "spatial_ref": xr.DataArray(0, attrs=crs.to_cf()),
        },
    )
    for band in BANDS:
        dataset[band].encoding.update(
            chunks=(1024, 1024),
            preferred_chunks={"y": 11264, "x": 11264},
            compressors=(
                BloscCodec(
                    typesize=2, cname="zstd", clevel=3, shuffle="shuffle", blocksize=0
                ),
            ),
            filters=(),
            shards=(11264, 11264),
            serializer=BytesCodec(endian="little"),
            fill_value=np.uint16(0),
            _FillValue=0,
            scale_factor=0.0001,
            add_offset=-0.1,
            dtype=np.dtype("<u2"),
        )
    return dataset


def _timestamp(item: pystac.Item) -> np.datetime64:
    value = item.datetime
    if value is None or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"Item {item.id} needs a timezone-aware STAC datetime")
    return np.datetime64(value.astimezone(timezone.utc).replace(tzinfo=None), "ns")


def add_sample_coordinates(ds: xr.Dataset, item: pystac.Item) -> xr.Dataset:
    """Add the source item's sample ID and acquisition time to a dataset."""
    return ds.expand_dims(sample_id=[item.id]).assign_coords(
        time=("sample_id", [_timestamp(item)])
    )


def _check_crs(ds: xr.Dataset, grid: Grid) -> None:
    if "spatial_ref" not in ds:
        raise ValueError("Source dataset must provide spatial_ref CRS metadata")
    crs = CRS.from_cf(ds["spatial_ref"].attrs)
    if crs.to_epsg() != grid.epsg:
        raise ValueError("Source CRS does not match the target UTM grid")


def write_cube(
    output: str,
    utm_zone: str,
    items: list[pystac.Item],
    *,
    on_progress: Callable[[int, int], None] | None = None,
) -> None:
    """Write synthetic tile data into a new EOPF4AI cube."""
    if Path(output).exists():
        raise FileExistsError(output)
    cube = load_cube_profile("sen2l1c", utm_zone)
    if not items:
        raise ValueError("STAC search returned no items")
    timed_items = sorted(
        ((_timestamp(item), item) for item in items),
        key=lambda pair: (pair[0], pair[1].id),
    )
    times = np.asarray(
        [timestamp for timestamp, _ in timed_items], dtype="datetime64[ns]"
    )
    items = [item for _, item in timed_items]
    sample_ids = [item.id for item in items]
    if any(not isinstance(value, str) or not value for value in sample_ids):
        raise ValueError("sample_ids must contain nonempty strings")
    if len(set(sample_ids)) != len(sample_ids):
        raise ValueError("sample_ids must be unique within the cube")
    Path(output).mkdir(parents=True, exist_ok=False)
    create_zarr_store(
        output,
        product_profile="sen2l1c",
        utm_zone=utm_zone,
        sample_ids=sample_ids,
        time_axis=times,
    )
    root = zarr.open_group(output, mode="r+")
    root.attrs.update(
        {
            "forge_links:status": "incomplete",
            "forge_links:source_catalog": CATALOG,
            "forge_links:source_collection": "sentinel-2-l1c-zarr3",
            "eopf4ai:processing_software": "forge-links",
            "eopf4ai:processing_version": __version__,
        }
    )
    if on_progress is not None:
        on_progress(0, len(items))
    for index, item in enumerate(items):
        ds = synthetic_tile(item)
        _check_crs(ds, cube.grid)
        if on_progress is not None:
            on_progress(index, len(items))
        ds = add_sample_coordinates(ds, item)
        ds = ds.drop_vars(["spatial_ref", "time", "sample_id"])
        region: dict[str, slice | Literal["auto"]] = {
            "sample_id": slice(index, index + 1),
            "x": "auto",
            "y": "auto",
        }
        ds.to_zarr(
            output,
            mode="r+",
            region=region,
            align_chunks=True,
            consolidated=False,
        )
        if on_progress is not None:
            on_progress(index + 1, len(items))
    root.attrs["forge_links:status"] = "complete"
