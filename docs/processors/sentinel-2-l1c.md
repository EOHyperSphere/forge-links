# Sentinel-2 L1C UTM cube

This experimental processor creates a local EOPF4AI data cube with 13 bands
in Zarr v3 format. It reads tile metadata from the
[EOPF Sample Service](https://stac.core.eopf.eodc.eu).

> **Note:** So far, the processor writes only synthetic pixel values, not
> satellite measurements. The next iteration will implement access to the
> actual EOPF Zarr Sample data.

## How the processor works

![The processor finds tiles in STAC, locates their pixels on the UTM grid and writes them to a cube.](../images/sentinel2-workflow.svg)

1. **Find tiles.** Search the STAC catalogue for Sentinel-2 tiles that
   intersect the requested area during the selected period.
2. **Locate pixels.** Use each tile's metadata to place its pixels on the
   10 m grid of the selected UTM zone.
3. **Write the cube.** Write the tile bands to a local Zarr store.

The cube can be used to check tile placement and band layout. It contains
no pixel masks or quality layers.

## Inspect the processor

Run the following commands from the Forge-LINKS repository to list the
available processors and inspect the inputs for the Sentinel-2 processor.

```sh
pixi run forge-links list-processes
pixi run forge-links get-process sentinel2-l1c-utm-cube
```

## Create a cube

Save the following request as `request.json`. The processor searches the
`sentinel-2-l1c-zarr3` collection for tiles that match `bbox` and `datetime`.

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

- `output` must be a new local path.
- `utm_zone` must match the tiles' UTM zone and hemisphere.
- `bbox` gives the western, southern, eastern and northern bounds in degrees
  (WGS 84).
- `datetime` gives the start and end of the search interval.

The search requires an internet connection. **The processor writes whole
tiles** for now even for a small bounding box. Start with a short time interval
to limit memory use, disk space and processing time.

All selected tiles must align with the 10 m grid of the requested UTM
zone and fit within it. The processor does not reproject, crop or merge
tiles.

```sh
pixi run forge-links execute-process --request request.json
```

## Check the result

On success, the JSON result contains the local path (`return_value.output`)
and the number of tiles written (`return_value.tile_count`).

To inspect the example without loading the full cube, open Python with
`pixi run python` and read the store metadata and the first tile ID.

```python
import zarr

cube = zarr.open_group("cube.zarr", mode="r")
print(cube.attrs["forge_links:status"])
print(cube["tile_id"][0])
print(cube["b04"].shape)
```

The status should be `complete`. Each band has its own array with dimensions
`(time, y, x)`. For the red band (`b04`), the first number in the printed
shape should match `tile_count`.

Each tile has a separate entry on the time axis. In the example below,
four tiles share the same acquisition time but have different `tile_id` values.

![Six tiles appear on the time axis. Four were acquired at 10:33:49 UTC on 14 December.](../images/sentinel2-time-axis.svg)

## If a run fails

| What happened | What to check |
| --- | --- |
| The search returned no items | Check the area and time interval. No cube was created. |
| The output path already exists | Choose a new path. The processor cannot append to or resume an existing cube. |
| A tile does not match the grid | Check that every selected tile belongs to the requested UTM zone and aligns with its grid. |
| Writing stopped partway through | Inspect the output before retrying. A partial store may remain on disk. |

If `forge_links:status` is missing or set to `incomplete`, the store may
contain partial data. Use a new output path when retrying.

## Python and Procodile

In Python, run the processor with `sentinel2_l1c.run(inputs=request)`, as shown
in the `examples/sentinel2_l1c_utm_cube.ipynb` notebook. Import
`sentinel2_l1c` and `Sentinel2Inputs` from
`forge_links.processors.sentinel2_l1c` to create the request and run it.

If the processor finds no tiles, use the helper function `search_items` from
`forge_links.ops.sentinel2_l1c` to explore the available tiles and adjust the
search. 

For Eozilla Procodile, the process is available through the registry
`forge_links.processors.sentinel2_l1c:registry`.
