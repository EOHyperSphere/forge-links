# Architecture and design

Each Forge-LINKS processor handles a particular data source. It uses an
EOPF4AI profile to organise the output in the same format as the
corresponding Forge training data.

## General processing workflow

A request specifies an area and a time period. The processor selects
matching observations and arranges them in a data cube.

![A processor selects source data based on the request and uses the EOPF4AI profile to organise the output cube.](images/processing-workflow.svg)

The intended workflow has three steps.

1. **Find the data.** Identify source products that cover the requested
   area and time period.
2. **Prepare the observations.** Read the measurements and place them on
   the target grid. Keep track of missing values and quality flags.
3. **Write the cube.** Store the values with their coordinates, observation
   times and a record of the source products and transformations.

## Components and responsibilities

| Component | Responsibility |
| --- | --- |
| Processors | Define inputs and outputs, register each process with [Procodile](https://eo-tools.github.io/eozilla/procodile/) and run the processing steps in order. |
| Processing functions | Access source data, prepare observations and write the result. |
| The `eopf4ai` package | Supply the profile and grid definitions and create the empty Zarr store. |

## Integration with EOPF4AI

A data cube groups observations by location and time. The EOPF4AI profile
defines which variables the cube contains, what their values mean and how
to store them. Forge-LINKS uses these definitions when it fills the cube.

For example, zero can be a valid measurement. The profile defines how to
mark missing data so that software can distinguish it from a measured zero.

The goal is for the same reader to open a prepared Forge dataset and an
on-demand cube for the same product. The [roadmap](roadmap.md#compare-with-forge-and-bench)
describes how to check this.

## Remote processing

Processing currently runs locally and returns a file path. Access to the
result requires access to the same filesystem.

A future [service interface](roadmap.md#provide-a-service-interface)
would let clients submit jobs, check their status and retrieve the
result remotely through OGC API – Processes.

![A remote client submits a job and checks its status through OGC API – Processes. The processor reads the source data and writes an EOPF4AI cube.](images/proposed-service.svg)
