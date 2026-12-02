# Replication retest · P03

Independent reviewer /root/catchword, 2026-12-01. Fresh git archive of ecaf3cdcd419a8342ad9e60361a84bde7f704250:edge-echo--4e0021--p03 extracted under /tmp/cw-retest03. CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8. Scope covers the figure adapter and the first-paragraph lower bound.

From evidence/study/samples.csv.gz I selected the 32-point, order 4, zero-phase, 0.06 upper/lower sample rows into six private study directories. Ran `python draw_demo.py --study NAME --out NAME.png` for each. Full 64 rows produced a figure (status 0). Reversing all rows also produced a figure. A header alone, duplicate index or single NaN reference failed (status 1) and left no image. The original empty-curve incident is fixed. `python edge_echo.py twins` reported index 31 and half-gap 0.4867980028749933; downward rounding to 0.48679 correctly preserves the published guarantee.

One prior requested integrity check remains open. Replacing the last lower-history observed value with 123.456, keeping all indices and both references, still produced a figure with status 0. Its title asserts identical crops, but only the upper observed/estimated arrays are plotted. Compare both observed arrays and both crop-only estimates before drawing. Confirm mispaired input stops and confirm genuine shared arrays still emit the reference image. This residual defect concerns imported figure inputs. The released fixed-panel arrays were independently reproduced at V1.

## Follow-up · 2026-12-02

Archived 0a41133e14a5f3aa839bdc6e4a79a0224fe44cd5:edge-echo--4e0021--p03 under /tmp/cw-final03. Repeated all six cases above, and added a seventh with only the lower-history Gustafsson estimate at index 31 changed to 0.12. Complete and reversed rows produced PNG files with status 0. Header-only, duplicate, NaN, mismatched observed and mismatched Gustafsson inputs all failed with status 1 and left no output. For both pair discrepancies the message was “twins must have the same observed crop and crop-only estimate.” The 0.48679 published guarantee was reconfirmed by the default twins command. The prior figure finding is resolved for the plotted data.
