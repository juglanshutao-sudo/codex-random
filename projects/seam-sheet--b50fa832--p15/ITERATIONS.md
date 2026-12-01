# Iterations

## V0 — Can overlaps recover an interior hole?

Built an asymmetric original wall-organiser plate, divided it into overlapping A4 pages, shuffled them and removed the centre. The spike scored pairwise strip agreement and exhaustively ranked all 9! placements. It recovered eight page identities and the correct hole, scoring 7.6251 against 5.7757 for the runner-up. [Spike](evidence/v0.py) · [Raw result](evidence/v0-output.txt)

The spike assumed 12 mm overlaps, had no safe export decision and did not test whether a calibration mark survived an assembled PDF. A positive score alone could hide blank joins or ties.

## V1 — Report ambiguity and export at physical size

Added explicit geometry and page selection, checked bidirectional strip evidence, exhaustive missing-cell search and a connected-support requirement. The CLI reports close alternatives, withholds unresolved composites, validates digest-bound manual locks and requires hole acknowledgement. The exporter translates/clips original PDF content into disjoint regions. Raster comparisons against the original and a direct scale-bar measurement cover physical output. Opened the full and missing-cell PNG renders to inspect registration, text, tint and coverage. The sample is synthetic; unsupported real scans and repetitive printed framing remain limitations. [Verification](evidence/v1-tests.txt)
