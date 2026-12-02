# ShapeLedger · 形档验收台

Before handing off an ESRI shapefile, run a physical slot audit of its geometry, offset index and dBASE attribute table. A bad index entry reports both the byte to inspect in the SHX and the expected address in the SHP. A deleted DBF slot keeps its physical position. The report can be compared with a replacement from the data provider.

From this directory, with Python 3.8+ and the standard library:

```sh
python shapeledger.py data/ne_110m_geographic_lines.shp
python shapeledger.py data/ne_110m_geographic_lines.shp --format json --output audit.json
python shapeledger.py data/ne_110m_geographic_lines.shp --format csv --output slots.csv
python -m unittest discover -s tests -v
```

The clean fixture gives six slots in each component and zero findings. JSON includes source SHA-256 values, findings and every slot. CSV exports the physical ledger. All addresses and lengths in reports are bytes, zero-based from the start of the named file. Slots start at one. An SHX target is the SHP record header address. Its length excludes the eight header bytes. Inspect JSON for errors when CSV mode returns 1.

Return codes are 0 for no detected findings, 1 for findings (including missing or unsupported components), 2 for invalid command or I/O failure. Use the same stem with lowercase or uppercase extensions. Audit an unpacked, stable, local dataset that fits in memory. The tool writes only the selected report.

2D Null, Point, PolyLine, Polygon and MultiPoint record layouts are supported. Checks include geometry length, coordinate finiteness, multipart boundaries and ring closure. dBASE III checks focus on descriptor widths, physical rows, termination, and deletion flags. Z, M, MultiPatch and other DBF dialects produce findings. Field values, ring topology, CRS, attribute meaning and encodings are outside the audit. A bad SHP record length can make later record boundaries unknowable. Treat later count differences as secondary findings.

[Use case, references and attribution](docs/design.md) · [Stage evidence](docs/stages.md) · [Real dataset ledger](evidence/natural-earth.csv)

## Extent checks

Compare each record's declared XY bounds with extrema recomputed from its vertices. JSON and CSV slot rows contain measured `xmin`, `ymin`, `xmax`, and `ymax` in dataset coordinates. For a complete SHP scan with usable coordinates, JSON also reports `measured_extent`. ShapeLedger compares that extent to both component headers. A stale limit produces a finding at the specific eight-byte field. An incomplete geometry scan or an all-null layer leaves the overall measured extent unset. The comparison uses exact binary64 coordinate extrema and covers physical slots, including deleted DBF entries.

The optional independent check `python evidence/check_extents.py` requires GDAL's Python bindings. It reads vertices through OGR, reopens both exported formats, and checks three deliberately stale extent values against the original coordinates. [Measured results](evidence/v3-extents.json)
