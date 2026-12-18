## Changes in 0.1.0.dev0 (in progress)

* Update the Sentinel-2 L1C processor to use the current EOPF4AI product
  profile and sample-based store creation API.
* Use STAC item IDs as unique sample IDs, retain acquisition times per sample,
  and write bands using unsigned 16-bit encoding, matching EOPF Sentinel-2 data.
* Update the processor documentation, example notebook and integration tests for
  the sample-based cube layout.
