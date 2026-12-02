# Iterations

## V0 — Can overlaps recover an interior hole?

Built an asymmetric original wall-organiser plate, divided it into overlapping A4 pages, shuffled them and removed the centre. The spike scored pairwise strip agreement and exhaustively ranked all 9! placements. It recovered eight page identities and the correct hole, scoring 7.6251 against 5.7757 for the runner-up. [Spike](evidence/v0.py) · [Raw result](evidence/v0-output.txt)

The spike assumed 12 mm overlaps, had no safe export decision and did not test whether a calibration mark survived an assembled PDF. A positive score alone could hide blank joins or ties.

## V1 — Report ambiguity and export at physical size

Added explicit geometry and page selection, checked bidirectional strip evidence, exhaustive missing-cell search and a connected-support requirement. The CLI reports close alternatives, withholds unresolved composites, validates digest-bound manual locks and requires hole acknowledgement. The exporter translates/clips original PDF content into disjoint regions. Raster comparisons against the original and a direct scale-bar measurement cover physical output. Opened the full and missing-cell PNG renders to inspect registration, text, tint and coverage. The sample is synthetic; unsupported real scans and repetitive printed framing remain limitations. [Verification](evidence/v1-tests.txt)

## V2 — Make missing-content labels portable

The independent reviewer found that an imported pattern form already contained the standard font. MuPDF displayed the missing-area label even though the assembled page's own resource dictionary lacked its font. Reproduced the failure with both Poppler utilities: `Unknown font tag 'helv'`, no extracted marker. Added a failing test exercising the real exporter. The exporter now draws missing-region marks before importing any source forms, establishing the font in page scope. It centres and enlarges the label. Regenerated the incomplete PDF and opened its fresh Poppler rendering. The label now extracts as MISSING TILE; 779 dark pixels are visible inside the tinted rectangle at 72 dpi. All eight tests in this iteration passed. [Reviewer report](reviews/acceptance.md) · [Owner verification](evidence/v2-tests.txt) · [New render](evidence/hole-assembled.png)

## V3 — Decide where to look when many layouts tie

The V1 report showed only the leading five layouts. A sewist faced with dozens of equivalent orders had to find a discriminating page manually. The ranker now retains every candidate inside the decision margin, counts the possible occupants of each grid cell, and proposes a cell that minimises the worst remaining ambiguity. It writes a separate input-bound lock file for every possible occupant, preserving earlier observations. This adds a repeatable way to incorporate details known to the sewist even when a pattern's regular grid or overlap score cannot resolve the order.

Built a three-page cord-band fixture with identical seam evidence and three different hardware/placement labels. All six orders tie, exceeding the five displayed grids. The first anchor splits the set 2/2/2. Choosing the page labelled STUD for the left end leaves two orders. Choosing FOLD for the middle leaves one. Verified both locks in the final report, exact grid, 160 × 50 mm sheet and 100.00 mm between the coloured snap centres in an independent 254 dpi Poppler render. Opened the render and confirmed STUD, FOLD and SOCKET in order. The algorithm still requires credible external evidence for a lock. [Verification](evidence/v3-tests.txt) · [Band render](evidence/band-final.png)

## V4 · preserve small print across PDF readers

Final review found that Poppler 26.05 substituted the unembedded label font with visibly touching letters, although 25.03 printed it correctly. Embed a minimal DejaVu Sans Bold subset containing the letters of MISSING TILE and its space. Both Poppler builds now produced eleven separated glyphs at 254 dpi on the saved missing-centre pattern. The regression also measures separated ink runs at 72 dpi, and the text layer stays extractable. [Printed label](evidence/missing-label.png) · [Verification](evidence/v4-marker.txt)
