# P08 independent ordinary review

Reviewed frozen commit `d71bab39384cd28c4340d8a2bf3e105fe163a660` on 2026-12-01 from an archive of the ShapeLedger directory. Reviewer was the P12 owner, separate from P08 development. The runnable V1 passed its ordinary clean, mutation, export and error paths. Two changes are requested before acceptance.

## Independent observations

- All seven bundled tests passed. The five fixture files matched `sha256sum -c evidence/SHA256SUMS`. GDAL 3.10.3 opened the Natural Earth layer as Line String with six features. The audit gave six SHP/SHX/DBF slots, zero findings and SHP bytes 100, 5948, 11780, 17676, 23524 and 29372. An independently parsed CSV and JSON agreed on all six addresses.
- On a copy, changed the SHP big-endian first record number at byte 100 to 7, the sixth SHX target at byte 140 to zero, and the first DBF marker at byte 1185 to 0x31. JSON gave exit 1 and the expected three diagnostics on physical slots 1, 6 and 1.
- Used `ogr2ogr -f 'ESRI Shapefile' target.shp source.geojson` with a two-feature GeoJSON per geometry. The first features were Point (23,19), MultiPoint [(1,2),(5,8)], a three-point line, and a four-point closed triangular ring respectively. Each second feature had null geometry. All four file sets audited cleanly with the respective 2D type followed by Null. Modifying the ring's last x coordinate produced `ring_open`.
- Deleting SHX returned status 1 and `missing_file`. Supplying a PRJ path as the primary input or selecting an output under a missing directory returned status 2.

## Required revisions

1. **A zero-width numeric descriptor can receive a clean bill of health.** In a copy of the shipped DBF change the first descriptor width at byte 48 from 10 to 0 and the second at byte 80 from 50 to 60. Physical row width stays unchanged, but the numeric `scalerank` field has no storage. V1 reports zero findings. Check individual field widths for at least the supported basic descriptor types and identify the descriptor byte. Retest this mutation alongside the unchanged real fixture.
2. **Nonfinite coordinate diagnostics can direct the reader to the other coordinate.** For a Point in the first SHP record replace only the eight Y bytes at offset 120 with a little-endian double NaN. V1 reports `nonfinite_xy` at byte 112, where the finite X remains 23. Multipart records likewise report the beginning of the XY pair when Y is bad. Report the actual component offset and exercise X-only and Y-only mutations in a Point and a multipart or MultiPoint shape. The ordinary workflow depends on meaningful byte locations.

This review covers common 2D geometry and physical record consistency. No independent claim is made about topology, field-value semantics, or large-file performance.
