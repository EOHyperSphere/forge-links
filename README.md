# Forge-LINKS

Forge-LINKS is part of EO HyperSphere and aims to prepare Earth observation
data on demand in the EOPF4AI format. The experimental Sentinel-2 L1C
processor creates a local data cube using real tile metadata and
**synthetic pixel values**.

## Quick start

Install [Pixi](https://pixi.sh/) and clone the
[eopf4ai repository](https://github.com/EOHyperSphere/eopf4ai) alongside
this repository at `../eopf4ai`. Run the following commands from the
Forge-LINKS directory to install dependencies and list available processors.

```sh
pixi install
pixi run forge-links list-processes
```

Follow the [Sentinel-2 guide](docs/processors/sentinel-2-l1c.md) or the
[example notebook](examples/sentinel2_l1c_utm_cube.ipynb) to create and
inspect a cube.

## Development

- Run tests with `pixi run tests`.
- Run code checks with `pixi run checks`.
- Preview the [documentation](docs/index.md) with `pixi run -e doc docs-serve`.
