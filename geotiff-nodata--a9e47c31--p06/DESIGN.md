# Seam Ledger · 拼幅溯源簿

P06 / batch 20261201-a9e47c31 / owner p06. Practical GIS command-line tool.

A GIS analyst receives adjacent, overlapping single-band terrain grids. The delivery is one north-up ASCII elevation raster, a grid of winning source IDs, a grid of valid observation counts, a disagreement CSV and a portable audit manifest. The two audit rasters have the same geotransform as the mosaic, so a GIS can overlay them directly.

**Need.** GDAL’s DTM tutorial works from real 5 m IGN RGE ALTI tiles for Territoire de Belfort, indexes the separate ASCII files and clips the unified terrain. Rasterio documents source-order precedence. Together these show a real tiled workflow and a real choice over overlapping valid pixels. Our inference is that cell-level origin and disagreement records can help an analyst inspect a merge before running terrain analysis. We have no user interview or measured time saving. [GDAL DTM tutorial](https://gdal.org/en/stable/tutorials/raster_dtm_tut.html) · [Rasterio merge](https://rasterio.readthedocs.io/en/stable/api/rasterio.rio.merge.html)

| Reference inspected on 2026-12-01 | Decision and comparison target |
| --- | --- |
| [Esri ASCII raster specification](https://help.arcgis.com/en/arcgisdesktop/10.0/help/009t/009t0000000z000000.htm), documentation | Normalize matched center/corner pairs and preserve north-first serialized rows. Cross-open asymmetric extents. |
| [GDAL AAIGrid](https://gdal.org/en/stable/drivers/raster/aaigrid.html), documentation and installed driver | Write square-cell grids with common georeferencing, numeric NoData and optional identical projection sidecars. Reopen output independently in GDAL. |
| [rio merge](https://rasterio.readthedocs.io/en/stable/api/rasterio.rio.merge.html), documentation | Support source-order first/last and extrema among valid observations. Add fail-on-disagreement and record selected source per cell. |

**Scope and choices.** Single resolution and coordinate system, square cells, exact geographic alignment, case-insensitive headers, per-source numeric NoData. Values compare in decimal arithmetic. Publish an output directory only after validating the whole job. Check projection sidecar presence and content conservatively. The input provider is responsible for vertical datum and units. Large national virtual rasters and reprojection remain GDAL workflows. The historic directory slug is a batch identifier. All raster I/O here is ESRI ASCII Grid.

**Difficulty.** Header origin is at the south while rows begin in the north. Mixing center and corner origins can corrupt an entire seam by half a cell. A valid elevation can also equal another file's missing-value sentinel. The highest initial uncertainty was georeferencing across center/corner inputs. V0 compared both transforms against the installed GDAL driver. [Probe](evidence/origin_probe.py) · [Measured transforms](evidence/v0.json)

**Acceptance.** Reconstruct a crop of the Jacksboro Fault sample terrain through overlapping tiles. Catch an intentionally changed height, verify the winner and valid-observation counts, preserve genuine holes, reject a half-cell shift and an output sentinel collision. Reopen the exported grids, compare with a known matrix and exercise a failed write followed by a successful retry. Project source, CLI, fixtures, instructions, verification and audit evidence live alongside this charter.

### Acceptance examples

| Situation | Directly observable result |
| --- | --- |
| A center-origin tile starts one full pixel east of a corner-origin tile, both on a 5 m lattice | Top rows line up. GDAL reports the shared north edge and 5 m negative y step. |
| West observation 418 and east observation 425 at the same cell | Strict mode names the cell and fails before publishing. First/min select west. Last/max select east. The disagreement record identifies both values and the winner. |
| A single missing observation in the overlap | The other tile supplies the height in every policy. Coverage is one. |
| Neither tile observes a cell | Elevation is output NoData, source ID is zero and coverage is zero. |
| Wrapped ASCII value stream, mixed-case header and omitted NoData header | Dimensions determine rows, case is ignored and the Esri default is -9999. |
| Another source legitimately contains -9999 | The default output sentinel collides. A different output sentinel allows a lossless rerun. |
| Two valid overlaps are equal | Strict mode accepts the cell. First/min/max retain earliest tied source, last picks the last source. |
| Two projections disagree or only one source provides a sidecar | The job fails before publication. Unreferenced input is allowed if every tile lacks a sidecar. |
| A bad final token arrives after several completed rows | Temporary output is discarded. The same destination can be used after correcting the input. |
