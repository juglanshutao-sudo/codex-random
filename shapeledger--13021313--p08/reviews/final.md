# P08 independent final retest

**Pass for the reviewed scope.** Reviewed an archive of commit `8faa1205bc9fbaed8fab0b3080eae2b69346a8c6` on 2026-12-02 as the original P12 independent reviewer. Both V1 findings are closed. V3's record and file extent checks agreed with independent GDAL 3.10.3 readings.

- On the original Natural Earth DBF, setting the widths at bytes 48 and 80 to 0 and 60 left the aggregate width intact. The command returned 1 and emitted exactly one `dbf_field_width` at byte 48. The unmodified six-slot dataset returned 0.
- Wrote separate NaN values into independent GDAL-generated Point X and Y fields at bytes 112 and 120, and MultiPoint X and Y fields at bytes 148 and 156. Each file returned 1 with exactly one `nonfinite_xy` at the changed component's byte. In each case the layer measurement was withheld.
- Compared native OGR geometry envelopes for all six Natural Earth features with both JSON and reopened CSV. All 24 component values in each export agreed exactly. On a copy, changed the first record's maximum Y at byte 136 to 170.875, and the SHP and SHX header maximum Y values at byte 60 to 250.25. The audit returned 1 with exactly those three locations and retained the vertex-measured layer maximum Y of 89.99999550842358. `ogrinfo -al -so` printed the stale 250.250000 maximum. The project's separate vertex-walking oracle reproduced its archived maximum-X experiment as well.
- Re-ran the original independent checks of four GDAL-created geometry types with null companions, byte mutations in each file, coordinate-index export agreement, ring closure, missing files and invalid output destinations. All passed. The frozen package's 11 unit tests also passed.

To repeat the ordinary acceptance checks, run `python -m unittest discover -s tests -v` and `/usr/bin/python3 evidence/check_extents.py` from the project directory on a GDAL-enabled system. Inspection covers physical XY geometry bounds, byte diagnostics and slot structure.
