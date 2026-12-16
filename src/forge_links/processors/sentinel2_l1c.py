"""Procodile process for a Sentinel-2 L1C UTM cube."""

import logging
from typing import Literal

from procodile import ProcessRegistry
from pydantic import BaseModel, ConfigDict, Field

from forge_links import __version__
from forge_links.ops import sentinel2_l1c as ops


class Sentinel2Inputs(BaseModel):
    """Inputs for the experimental Sentinel-2 L1C cube processor."""

    model_config = ConfigDict(extra="forbid")

    output: str = Field(description="New local output Zarr store path.")
    utm_zone: str = Field(description="UTM zone and hemisphere, for example 32N.")
    bbox: tuple[float, float, float, float] = Field(
        description="STAC search bounding box in WGS 84 longitude and latitude."
    )
    datetime: tuple[str, str] = Field(description="STAC datetime interval.")
    collection: Literal["sentinel-2-l1c-zarr3"] = "sentinel-2-l1c-zarr3"


class Sentinel2Output(BaseModel):
    """Local output and summary; the path requires an accessible shared filesystem."""

    output: str
    tile_count: int


logger = logging.getLogger(__name__)
registry = ProcessRegistry()


@registry.process(
    id="sentinel2-l1c-utm-cube",
    version=__version__,
    title="Synthetic Sentinel-2 L1C UTM cube (experimental)",
    inputs_arg=True,
)
def sentinel2_l1c(inputs: Sentinel2Inputs) -> Sentinel2Output:
    """Create a synthetic Sentinel-2 L1C UTM cube from STAC item grids."""
    last_progress = -1

    def progress(completed: int, total: int) -> None:
        nonlocal last_progress
        percent = int(completed * 100 / total)
        if percent != last_progress:
            logger.info("Processed %s/%s tiles (%s%%)", completed, total, percent)
            last_progress = percent

    items = ops.search_items(inputs.bbox, inputs.datetime, inputs.collection)
    ops.write_cube(inputs.output, inputs.utm_zone, items, on_progress=progress)
    return Sentinel2Output(output=inputs.output, tile_count=len(items))
