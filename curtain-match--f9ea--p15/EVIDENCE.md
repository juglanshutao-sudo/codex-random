# Validation and version history

All example stock lengths, phases and window combinations are illustrative. The published Studio 12 worksheet and two manufacturer pattern-repeat specifications are identified in README. No physical fabric, printer calibration or test user is claimed.

| Stage | Goal and substantive change | Observed evidence | Remaining at that stage |
|---|---|---|---|
| V0 | Enumerate all four-panel cutting orders in integer half-millimetres. Test header offset and exact roll boundary. | Run `python3 evidence/v0.py`. [Output](evidence/v0.json) gives optimum 11600 mm against 12320 mm in hanging order. Removing 1 mm from an exact-fit roll makes it insufficient. | No editable or printable work ticket. |
| V1 | Build an offline workbench, subset optimizer, half/quarter/signed/straight registration, original textile proofs, CLI and job round trip. | [Freeze](evidence/v1-freeze.txt). Independent oracle tested 56 additional jobs, including fractional and negative shifts. Exported PNGs were opened blind. | Mobile navigation, arc tile continuity, invalid hidden custom-offset field, and missing printed bottom-fold positions identified in independent review. |
| V2 | Rebuild the periodic textile paths, enlarge panel labels, strengthen seams, remove unsupported glyph, add jump links, ignore inactive measured input, and print complete fold positions, stock and registration. | [Freeze](evidence/v2-freeze.txt). Independent Chromium replay recovered from clearing measured offset then choosing half drop, printed bottom fold 11450 mm, saved/reopened actual job and reopened SVG. [Visual evidence](evidence/v2/quarter.png) | A clean computed diagram could not expose the consequence of drawing a chalk line at the wrong roll position. |
| V3 | Add measured-mark reconstruction, signed seam diagnostics, separate checks of first heading, roll overrun and overlapping intervals, accessible problem list and exported/reopened actual-mark diagram. | [Freeze](evidence/v3-freeze.txt). Moved P02 by 60 mm, exported two wrong seams and preserved the third. Cross-checking a uniform 5 mm shift found a heading error with all seams still aligned; an entire-repeat shift could hide a panel overlap in a phase-only test. [Readback](evidence/chalk-error.json) | Stretch, skew, split widths, railroading and physical sewing are outside this whole-width rigid model. |

## Reproduce

```sh
node test.js
python3 evidence/v0.py
python3 browser_check.py
python3 proof_check.py
pdfinfo evidence/studio-ticket.pdf
pdftotext -layout evidence/studio-ticket.pdf -
sha256sum -c evidence/v3-freeze.txt
```

Node 24.22.3, CPython 3.12.14, Chromium 156 and Python Playwright were used on Linux. Optional browser checks require Playwright and a Chromium executable at /usr/bin/chromium. They serve the product assets to Chromium within the test process, exercise the normal controls and inspect downloaded files. The application itself has no external runtime libraries.

- [Node test output](evidence/tests.txt) includes an independent brute-force, tick-scan oracle over 192 small jobs, published workroom examples, 0.01 mm roll cutoff, fold readback and chalk overlaps.
- [Desktop](evidence/desktop.png), [390 px mobile](evidence/mobile.png), [quarter-drop](evidence/quarter.png), [chalk fault](evidence/chalk-check.png). Checked keyboard-accessible native controls, invalid-to-valid recovery, jump links, measured-to-half switch, save/open, short-roll and actual SVG export. Printed a [one-page A4 ticket](evidence/studio-ticket.pdf); extracted fold coordinates with Poppler.
- [Scaled render readback](evidence/scale-readback.json) checks actual SVG root dimensions at 1:40 and renders two motifs in Chromium. After removing rulers and seam overlays, moving P02 by 120 mm increased pixel differences at both adjacent joins. The untouched third join retained the same measured value in each example. Edges are rasterized; the software coordinate check is exact on its integer grid.
- [Independent review and reproductions](../_lab/batches/20261201-f9ea0616/reviews/P15-review.md). SHA-256 binds the product code at each freeze. The author and reviewer used separate oracles.
