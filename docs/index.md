# Forge-LINKS

> **Note:** This repository is under active development. Its interfaces and
> functionality may change.

Forge-LINKS aims to prepare Earth observation data on demand for a selected
area and time period. The output follows the same format as the training
data provided by Forge, so models can use observations from new regions
or time periods.

This documentation presents the intended architecture, an experimental
processor and the work planned to develop Forge-LINKS into an operational
translation layer.

## Training data and on-demand observations

![Forge prepares training samples in advance. Forge-LINKS aims to supply data on demand in the same EOPF4AI format.](images/forge-data-paths.svg)

**Forge** provides static training samples. **Forge-LINKS** is designed
to prepare only the requested observations from the same sources. This
avoids converting the entire archive in advance.

Both use **EOPF4AI** to define the grid, variables and metadata.

## Current prototype

The experimental [Sentinel-2 L1C processor](processors/sentinel-2-l1c.md)
builds a local data cube using real tile locations and acquisition times.
The prototype uses **synthetic pixel values** to test the cube layout
without reading satellite imagery.

The prototype supports regional UTM grids. Support for the global HEALPix
grid is a future goal. See [Getting started](getting-started.md) to set up
the project and try the processor.

See [Architecture and design](design.md) for the full connector and service
concept, the [processor guide](processors/sentinel-2-l1c.md) for the example
in action, and the [roadmap](roadmap.md) for next steps.
