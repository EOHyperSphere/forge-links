# Roadmap

Forge-LINKS is at an early prototype stage. The
[architecture](design.md) describes the intended connector package; this
page identifies the work needed to progress from the current
[Sentinel-2 example](processors/sentinel-2-l1c.md) towards that design.

## Develop the Sentinel-2 processor

Replace synthetic pixels with Sentinel-2 L1C measurements from the EOPF Zarr
Sample Service. Define and implement reproducible mappings from the 10 m,
20 m and 60 m source bands to the target grid. Verify that translation preserves
source values, missing-data indicators, masks, quality flags and metadata.

## Add source and grid coverage

Develop translation processors for further Forge-supported sources. The
following are candidates; Forge-LINKS does not yet process them.

| Source | Data product |
| --- | --- |
| Sentinel-1 | Level-1 GRD radar imagery |
| Sentinel-3 OLCI | Full-resolution Level-1 radiances (EFR) |
| Sentinel-3 SLSTR | Level-1 radiances and brightness temperatures (RBT) |
| Sentinel-5P | Air quality observations of CO, NO₂, SO₂ and O₃ |
| Copernicus DEM | GLO-30 elevation data |
| ERA5 | Weather reanalysis |

Add a global HEALPix output variant using the Forge transformation
conventions. Select refinement levels for each product according to its
resolution; for Sentinel-2, consider levels 19 and/or 20. Consider north and
south polar UPS grids where needed for high-latitude data. The current
prototype supports regional UTM grids only.

## Comparisons with Forge and Bench

Build verification workflows that compare translated outputs with Forge
reference datasets for the same observations. Check coordinates, values,
nodata, quality information, metadata and provenance. Assess UTM and HEALPix
consistency using suitable tolerances and class-agreement measures, including
round-trip checks where feasible. Use Bench tasks to verify that representative
models and evaluation workflows can consume the translated data.

## Evaluate on-demand retrieval

For the Sentinel-2 processor, investigate reading only the source data needed
for a requested area and time. Measure processing time and resource use for
a small set of representative requests, and document observed access limits
and constraints. Use these results to identify further improvements.

## Package and expose processors

Prepare processor specifications, configuration and execution instructions,
including source-to-output traceability and versioning. Package processors as
EO Application Packages and implement the OGC API – Processes service contract
and a reference API wrapper. Demonstrate process discovery, execution, status
monitoring and result retrieval on an EOAP platform. Add integration tests
for processor execution and packaging as those components become available.
