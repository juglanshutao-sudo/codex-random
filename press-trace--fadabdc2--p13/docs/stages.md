# Development record

## V0 · Between-count falsifier

Goal: establish whether an exchange can be missed at every whole count. The executable one-dimensional exchange uses paths x=t−1 and x=6−t, y=2, counts 1–6. An independent algebraic equality produces t=7/2. Ran `python3 -B probes/v0.py`. Whole-count gaps were 5, 3, 1, 1, 3, 5 m. At count 3.5 the gap was 0 m and both centers were at (2.5, 2). The 0.75 m threshold separates sampled and continuous decisions. [Recorded result](../evidence/v0.json)

## V1 · Author, reblock, call and print

Implemented the versioned score, strict checks, fractional counts, per-performer timed waypoints, exact pairwise segment projection, rehearsal queries, separate machine and print exports and three working examples. The source-grounded eight-dancer input encodes published CALLERLAB timing. Original exchange and edit give reproducible before/after reports. Initial workbook design uses numbered landings and directed, metre-scaled traces adjacent to the full-cast witness. Even printed in grayscale, numbered arrivals and a labeled nearest-pair readout remain available.

Ran `python3 -B verify.py`: 80 generated piecewise trajectory pairs compared with independent continuous ternary search on common intervals; all distances agreed within 1e−8 m. Also passed asynchronous line crossing, co-moving tie, end contact, threshold equality, invalid route/schema handling, 3 score recompiles and 6 XML parses. Outputs matched the committed packet fixtures byte for byte. Regenerated all six vector pages as three A4 landscape PDFs with Inkscape and PyMuPDF and confirmed their page bounds and text. Inspected the actual raster image of the exchange sheet. The mean stage pathway is an assumption and there is no observation of live practice.

V2 and V3 are reserved for independent review and its resulting changes. Current opportunity: a captain may need every distinct excursion below clearance in one transition and a specific rehearsal window for each.
