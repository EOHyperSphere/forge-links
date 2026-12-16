# Design and source review

## Scope and evidence

The proposal, negotiation answers, interface baseline, statement of work, information
day and kickoff material under `attic/inputs` establish Forge-LINKS as the on-demand
translation layer alongside Forge and Bench. Proposal requirements R-A1-LINKS-000–020
call for source-aware retrieval, EOPF4AI-aligned output and scalability; 060–070 add
UTM and HEALPix, nodata, quality and consistency; 075 onward address documented
service contracts; the connector package also needs traceability and deployment
artifacts. The interface baseline distinguishes the translation framework
(IF-A1-D4a) from service/API specification (IF-A1-D4b). Negotiation answers locate
the translation framework in WP1100 for early model validation and link it to WP1400.
These are project objectives; this prototype does not claim delivery or compliance.

The sibling `eopf4ai` draft supplies the profile, UTM grid and store creator. It
requires one time index per source tile, separate band arrays, 10 m pixel-centre
coordinates, Zarr v3 and encoded reflectance. The notebook instead experiments with
L2A, a conceptual grid, four bands in one array and a shared time index. Its STAC and
xarray access pattern is useful, but its layout and overlap semantics cannot be used
unchanged for the L1C model. Input calibration,
coverage semantics, versioning and spatial edge behaviour remain open.

## Boundaries

Reusable processing operations live under `src/forge_links/ops/`. Product-specific
Procodile definitions live under `src/forge_links/processors/`, with one module per
product, following the CAMS backend layout. The initial workflow has a single step.
The L1C request and result use serializable Pydantic models; the processor
orchestrates plain functions for discovery and synthetic cube creation. The current
processor uses STAC grid metadata and generates synthetic values, not imagery. The processor uses EOPF4AI's own store
creator instead of duplicating its model. The `forge_links.processors.sentinel2_l1c:registry` Procodile adapter publishes a typed process
description and logs tile progress during processing. Its
result contains a local path; remote result access and service error mapping need
design. Wraptile service deployment and EOAP packaging remain future work; the
registry alone does not establish OGC conformance.

Next decisions include per-source calibration and nodata rules, verification of
lower-resolution band resampling, quality and masks, cross-zone reprojection and clipping, model versioning,
output completeness, provenance, source licence, bounded requests, scalable shard
writes and concurrency. The target model also needs confirmation for UTM boundaries,
and coordinates. HEALPix, Forge/Bench equivalence checks, full
metadata, API/deployment artifacts, integration and performance tests are future work.
