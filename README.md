# Forge-LINKS

Experimental translation processors for EO HyperSphere. The first draft discovers
Sentinel-2 L1C Zarr v3 STAC items and creates an EOPF4AI UTM cube with **synthetic**
pixel values on their grids. It does not read satellite imagery.

## Start

Place the `eopf4ai` repository next to this repository. Pixi installs it in
editable mode, so changes to the local EOPF4AI checkout are available immediately.

Install [Pixi](https://pixi.sh/), then run `pixi install` and `pixi run tests`.
Use `pixi run checks` for lint, type and formatting checks, `pixi run format` to
apply isort and Black, `pixi run coverage` for test coverage,
and `pixi run -e doc docs` to build the documentation. Preview the site with
`pixi run -e doc docs-serve`.

The optional `dev` environment adds notebook and development tools; `test`, `doc`,
and `all` select the corresponding extras. Install one with `pixi install -e dev`
(or substitute another environment).

The [example notebook](examples/sentinel2_l1c_utm_cube.ipynb) walks through creating
and inspecting a draft Sentinel-2 L1C cube.

See [the processor guide](docs/sentinel2.md) for a request example and limitations. The draft's design and proposal traceability are in
[design.md](docs/design.md).

The processor exposes a synchronous Python interface, CLI, and Eozilla Procodile
registry. Use `pixi run forge-links list-processes` to list processors and
`pixi run forge-links execute-process --request request.json` to run a request. EO application packages, OGC API - Processes deployment and HEALPix output
are future work.
