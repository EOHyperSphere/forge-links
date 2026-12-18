# Architecture and design

This page describes the intended architecture of Forge-LINKS, the on-demand
translation layer of EO HyperSphere. The current implementation is an early
draft: the [Sentinel-2 L1C processor](processors/sentinel-2-l1c.md)
demonstrates local execution with synthetic pixels. Additional sources,
transformations and service deployment are planned; see the
[roadmap](roadmap.md).

## Forge, Forge-LINKS and EOPF4AI

![Forge prepares training samples in advance. Forge-LINKS aims to supply data on demand in the same EOPF4AI format.](images/forge-data-paths.svg)

Forge provides prepared datasets and their specifications. Forge-LINKS aims
to translate observations from Forge-supported sources on demand, extending
access beyond the areas and periods covered by those datasets. Both follow
EOPF4AI conventions for profiles, grids, variables, encoding and metadata.

Forge datasets provide reference outputs for verifying compatibility.
Comparisons must cover coordinates, values, missing data, quality information
and metadata; compatibility is not established by the current synthetic
prototype alone.

## Translation processors

Each translation processor handles a source and an output representation.
A request identifies the source, area and time period, target representation
and other processor-specific parameters. The processor discovers and retrieves
the relevant data, harmonises them to the target grid and writes an EOPF4AI
cube.

![A processor selects source data based on the request and uses the EOPF4AI profile to organise the output cube.](images/processing-workflow.svg)

1. **Discover and retrieve.** Find observations matching the request and
   access the necessary source products or their relevant portions.
2. **Translate.** Map observations to the requested spatial
   representation, preserving missing-data semantics and quality information.
3. **Write and document.** Produce the cube with coordinates, metadata and
   provenance linking the result to its inputs, transformations and versions.

Source archives differ in how they expose data. The intended architecture
separates the common request and output conventions from source-specific
retrieval. Where a source supports partial or chunk-level reads, processors can
retrieve only what is needed; other sources may require product-level access,
request aggregation, caching or intermediate staging. Retrieval strategies
must account for API limits, storage and transformation costs.

### Processor structure and implementation

![Concept for a translation processor built on the xcube ecosystem.](images/translation-processor.svg)

Translation processors are designed as deployable Python components. The
current prototype uses Pydantic input and output models and a
[Procodile](https://eo-tools.github.io/eozilla/procodile/) registry to expose
its process; processing functions handle source discovery and cube creation.
The `eopf4ai` package supplies the profile and grid definitions and creates
the output store.

A possible implementation for additional processors uses the xcube datastore
abstractions, including xcube-eopf and xarray-eopf for EOPF Zarr access, and
xcube-resampling for spatial harmonisation. HEALPix-aware
processing is an intended extension. Xarray, Dask and Zarr v3 support lazy
array processing and storage; generated cubes are intended for consumption by
PyTorch- and TorchGeo-compatible data loaders. These components describe the
proposed stack, not functionality already delivered by the prototype.

Processors are intended to be distributed as standard Python packages with
documentation, automated tests, static checks and reproducible Pixi
environments. Security scanning and container build verification are planned
as the delivery pipeline matures.

## Output representations and traceability

The target architecture supports both regional UTM and global HEALPix output
variants, using the Forge transformation conventions. Each representation must
preserve the meaning of the source observations, including nodata, quality
flags and metadata. Comparisons will use appropriate tolerances for continuous
data and agreement measures for categorical data; the grids are not expected
to be geometrically identical.

Processor specifications and outputs are intended to record source products,
processing parameters, grid and resampling choices, software versions and
other provenance needed to reproduce a result. For HEALPix, this includes the
level and mapping parameters. The current prototype records a limited set of
source and processing metadata and does not yet implement these complete
traceability or cross-representation checks.

## Packaging and service interface

![Processors packaged as EO Application Packages are orchestrated and published through OGC API – Processes for client access.](images/proposed-service.svg)

Each processor is intended to be delivered as an
[Earth Observation Application Package](https://docs.ogc.org/bp/20-089r1.html)
(EOAP), combining a container image with its workflow and execution
configuration. EOAPs make processors portable across compatible platforms and
workflow orchestrators. A specification package should describe supported
sources, assumptions, inputs, outputs, metadata mappings, parameters and
versions, together with execution and verification material.

An [OGC API – Processes](https://ogcapi.ogc.org/processes/) service is planned
to expose processor descriptions, accept requests, report job status and make
results available. Its service contract will also describe errors and how
execution identifiers and provenance are communicated. A reference API
wrapper and example calls are intended to demonstrate discovery, invocation,
status monitoring and result retrieval. Components from the
[eozilla suite](https://eo-tools.github.io/eozilla/) are planned for
implementation and demonstration; the packages and service contracts are
intended to remain usable on other compliant platforms.

The current processor runs locally and returns a path on the local filesystem.
An EOAP, remote processing service and reference wrapper are not yet provided.
