# Sentinel-2 L1C UTM cube draft

The processor searches the [EOPF Sample Service STAC](https://stac.core.eopf.eodc.eu)
collection `sentinel-2-l1c-zarr3`, derives a 10 m projected tile grid from each
item's `proj:bbox`, reflectance asset `proj:shape`, `gsd` and CRS, and writes
**synthetic constant values** for all profile bands. No satellite pixels are read.
Each item has a
separate time index; duplicate acquisition timestamps are retained.

A Procodile request selects the processor and provides its inputs:

```json
{
  "process_id": "sentinel2-l1c-utm-cube",
  "inputs": {
    "output": "cube.zarr",
    "utm_zone": "26N",
    "bbox": [-24.5, 38.2, -24.4, 38.3],
    "datetime": ["2026-12-15T12:40:40Z", "2026-12-15T12:40:42Z"]
  }
}
```

Save this as `request.json`, then run:

```sh
pixi run forge-links execute-process --request request.json
```

All 13 EOPF4AI reflectance arrays contain artificial values, with a different
constant per band. Values represent neither measurements nor simulated physical
reflectance. STAC geometry supplies the grid, not a valid-pixel mask; the complete
rectangular tile is filled. The bbox filters items and does not crop their pixels.
Tiles must have a matching CRS, aligned 10 m pixel centres and fit the target grid.
No reprojection, clipping, mosaic or quality layers are implemented. The store
records source item IDs and timestamps as coordinates; product assets are never opened.

Output must be a new local path. Creation and ingestion are not transactional: after a
failure the store remains marked `forge_links:status = incomplete` and must be removed
or inspected before another run. A complete marker means this draft's writes finished,
not that the cube has been scientifically validated. Sequential Xarray writes avoid
concurrent shard updates but the draft profile's large shards can be expensive in memory,
I/O and storage. Avoid large runs until measured and tuned.

The CLI reads a JSON request and emits a JSON result on success. Python callers can
use `search_items` and `write_cube` from `forge_links.ops.sentinel2_l1c`. Errors are raised to the caller;
no stable service error model, retry, authentication, incremental append,
or remote output is implemented. No live sample service integration test is included.

The 10 m tile from the [sample item](https://stac.core.eopf.eodc.eu/collections/sentinel-2-l1c-zarr3/items/S2C_MSIL1C_20261215T124041_N0513_R052_T26SQH_20261215T125305)
is 10,980 × 10,980 pixels. Writing all bands has substantial storage and runtime
cost even though the cube is sparse outside the tile. The implementation uses lazy
chunks and serial writes, but does not yet support spatial subsets. `xarray-eopf`
will be considered when it supports these source Zarr v3 products.

## Eozilla Procodile interface

The registry `forge_links.processors.sentinel2_l1c:registry` exposes the same processor through
Procodile. Inspect it with:

```sh
pixi run forge-links list-processes
pixi run forge-links get-process sentinel2-l1c-utm-cube
```

The output is a JSON object with the local store path,
and tile count. A remote caller needs a shared filesystem or a future
result-publishing mechanism to access the store. Progress is logged as tiles complete. Job progress reporting and cooperative
cancellation are not implemented. Exceptions are reported through the Procodile job, but a stable service
error mapping and OGC service deployment are not implemented. Cancellation or an
error can leave an incomplete store. The registry does not generate an EOAP.
