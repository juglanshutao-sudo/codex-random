# Development evidence

| Stage | Objective and change | Observed result | Remaining |
| --- | --- | --- | --- |
| V0 | Implement integer boundary walk with repeated-vertex splitting; probe a lake, island, and corner-sharing solids using the sample mask | Generated examples/atoll.wkt, four distinct polygon shells, one clockwise hole | Independent mask and boundary oracle |
| V1 | Deliver importable library, file/stdin CLI, canonical WKT, local-grid GeoJSON structure and diagnostics. Implement directed-edge parity and independent point-in-ring occupancy checks | ./verify.sh passed; evidence/check.json covers exhaustive 3×3 masks, 80 seeded masks, 4 named masks and all 3 saved exports | Independent review and external geometry engine comparison |
