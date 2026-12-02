# Scope and acceptance

A GIS data maintainer receives three companion files in a delivery. Their ordinary GDAL check opens the layer and reports its feature count, geometry and extent. A report that identifies the affected slot and both byte addresses lets the provider trace a shifted index entry before replacing the data. This workflow was exercised locally on 2026-12-01 against Natural Earth's public geographic-lines layer. It is a reproducible desk exercise. No user study or production deployment took place.

Two engineering challenges are keeping signed big-endian word counts separate from little-endian geometry data and preserving positional evidence when one companion ends early. A null shape and a deleted attribute slot were the main compatibility uncertainty. Acceptance requires six matched slots from the real sample, correct coordinates for a two-byte SHX offset mutation, detection of missing/truncated components, preservation of deleted slots and reopenable JSON/CSV reports. Python's standard library supplies decoding and exports. GDAL provides an independent observation.

## References consulted 2026-12-01

- The Esri 1998 technical description defines the 100-byte header, word units, shape codes, parts arrays and index records. These tables provide the binary-layout oracle. The auditor covers common XY geometries and skips measured, Z and patch layouts. [Esri Shapefile Technical Description, tables 1–7 and 17](https://www.esri.com/library/whitepapers/pdfs/shapefile.pdf)
- GDAL describes deletion flags, REPACK, optional DBF EOF markers, stale extents and rebuilding a missing SHX. ShapeLedger exposes deleted slots and offset discrepancies during read-only inspection. GDAL supplies broader decoding, editing and repair. [GDAL ESRI Shapefile driver](https://gdal.org/en/stable/drivers/vector/shapefile.html)
- GDAL ogrinfo is the baseline inspection tool. Its layer count and decoded features can be checked independently of the ledger's physical scan. The layer summary omits per-record index addresses. [ogrinfo command reference](https://gdal.org/en/stable/programs/ogrinfo.html)
- Natural Earth's original binary set provides real multipart lines and multilingual attributes. Its data terms allow public-domain redistribution. The included .shp, .shx, .dbf, .prj and .cpg are unchanged from nvkelso/natural-earth-vector commit ca96624a56bd078437bca8184e78163e5039ad19, 110m_physical/ne_110m_geographic_lines. Made with Natural Earth. [Pinned source](https://github.com/nvkelso/natural-earth-vector/tree/ca96624a56bd078437bca8184e78163e5039ad19/110m_physical) · [Terms](https://www.naturalearthdata.com/about/terms-of-use/)

## Independent baseline

`ogrinfo -al -so data/ne_110m_geographic_lines.shp` with GDAL 3.10.3 opened the ESRI Shapefile layer, reported Line String, 6 features and extent (-180.000000, -89.999996) to (180.003313, 89.999996). The ledger's sixth physical slot has 5 parts and 587 points. The tests verify both index claims against sequentially derived SHP boundaries. Input digests for all original components are saved in evidence/SHA256SUMS.
