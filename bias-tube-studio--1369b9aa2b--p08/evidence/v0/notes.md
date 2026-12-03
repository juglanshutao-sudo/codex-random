# V0 · Stitch-line experiment

The risky assumption was that a line marked at the raw edge could substitute for its stitch-line crossing. Coordinates here use straight grain for both axes. Two equal right triangles sewn a distance a from their vertical edges have stitch endpoints separated by S − a. Matching both endpoints translates the second piece by (−2a, −a). Its bias edge and the first triangle's bias edge are now (S − a)/√2 apart. This assumes aligned bias-edge intersections and trimmed dog ears. Press and measure the actual work before cutting.

The probe constructs those stitch segments and translates boundary points into their sewn positions. It enumerates geometric coincidences within 1e−8. The 18 in sample gave five 2¼ in rows and a 1.301145 in remnant. The seam-to-seam segment measured 24.395184 in. At shift +2, only right boundaries 0…3 coincide with left boundaries 2…5. At shift 0 all six boundaries pair with themselves. The choice to represent the strip interiors separately from their cut boundaries follows from this difference.

Run `python evidence/v0/probe.py` and compare with `observations.json`.
