# Getting started

Forge-LINKS includes an experimental Sentinel-2 L1C processor that creates
a local cube using tile metadata and synthetic pixel values. Searching for
tiles requires an internet connection.

## Set up the environment

Install [Pixi](https://pixi.sh/) and clone the Forge-LINKS and
[eopf4ai](https://github.com/EOHyperSphere/eopf4ai) repositories side by
side. The Pixi configuration uses the local `../eopf4ai` directory and
targets `linux-64`.

```sh
git clone https://github.com/EOHyperSphere/eopf4ai.git
git clone https://github.com/EOHyperSphere/forge-links.git
cd forge-links
pixi install
```

## Try the processor

List the available processors and inspect the Sentinel-2 processor's inputs:

```sh
pixi run forge-links list-processes
pixi run forge-links get-process sentinel2-l1c-utm-cube
```

Follow the [Sentinel-2 processor guide](processors/sentinel-2-l1c.md) to
create and inspect a cube. The repository also contains an
[example notebook](https://github.com/EOHyperSphere/forge-links/blob/main/examples/sentinel2_l1c_utm_cube.ipynb).
To run it locally, install the development environment and start JupyterLab:

```sh
pixi install -e dev
pixi run -e dev jupyter lab
```

## Development checks

Run these tasks from the Forge-LINKS repository root:

```sh
pixi run tests
pixi run coverage
pixi run checks
pixi run -e doc docs-serve
```

`checks` runs linting, type checks and formatting checks. Use
`pixi run lint`, `pixi run type-check` or `pixi run format-check` for
individual checks; `pixi run format` applies formatting.
