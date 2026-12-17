# Roadmap

The [Sentinel-2 prototype](processors/sentinel-2-l1c.md) runs locally and
uses synthetic pixel values. The aim is to provide real observations on
demand in a format that models trained on Forge data can use directly.

## Additional processors

The following data products are candidates for future support.
Forge-LINKS does not yet process them.

| Source | Data product |
| --- | --- |
| Sentinel-1 | Level-1 GRD radar imagery |
| Sentinel-3 OLCI | Full-resolution Level-1 radiances (EFR) |
| Sentinel-3 SLSTR | Level-1 radiances and brightness temperatures (RBT) |
| Sentinel-5P | Air quality observations of CO, NO₂, SO₂ and O₃ |
| Copernicus DEM | GLO-30 elevation data |
| ERA5 | Weather reanalysis |

## Read Sentinel-2 measurements

Replace synthetic values with Level-1C measurements and verify that the
cube preserves the source values, missing data, masks and quality flags.

Sentinel-2 bands have pixel sizes of 10 m, 20 m or 60 m. The processor
will need rules for mapping these bands to the target grid.

## Compare with Forge and Bench

Check that the same software can read a Forge dataset and an on-demand
cube for the same observations. Compare coordinates, values and metadata
on the supported grids. Use Bench tasks to check whether models can use
both datasets in the same way.

The current processor supports UTM only. Support for the global HEALPix
grid is planned.

## Make larger requests practical

Limit processing to the requested area to avoid reading and writing whole
tiles for small regions. Measure memory use, storage and processing time
to establish practical limits for larger requests.

## Provide a service interface

The goal is to make processors available through OGC API – Processes.
Clients could discover processors, submit jobs, check their status and
retrieve results remotely. Each processor could be distributed as an
OGC EO Application Package.
