# Build record

## V0 · Boundary probe

Question: can a net-zero change still identify a misplaced increase? With four old tops, an increase followed by a decrease and a single leaves four new tops. The first two must both point to 1.1, and the third must point to both 1.2 and 1.3. The final lateral edge must return to 2.1. A sum-only validator accepts moving the increase anywhere. The ordered cursor plus an explicit cyclic successor exposes the difference. Run `python3 evidence/probe.py` and compare with `evidence/v0-trace.txt`. V0 exercised the graph alone; source text and printable output remained to build.

## V1 · End to end

Implemented the grammar, bounded lazy expansion, both graph directions, cyclic successors, per-instance source coordinates, release diagnostics, SVG/HTML/plain text/JSON exports and the original cup study. `python3 -m unittest discover -s tests -v` runs five test methods including malformed sources, both marker failures, nested occurrence provenance, hand-calculated parent IDs and real CLI exports. `python3 evidence/external_check.py` checks a short published two-round input. `python3 stitchround.py examples/tidecup.round -o demo` gives counts 6, 12, 18, 18, 15, 15. The two malformed files in examples exit 2 and their captured error text is saved alongside this report. Remaining comparison gap: the circular map shows topology well at modest counts but paper users have to count around the ring to locate a particular address.

## V2 · Reviewed output integrity

The independent reviewer reproduced two V1 failures at commit `c9a7e031`: compiling from an output named worksheet.txt destroyed the source and a directory named chart.svg interrupted publication after two earlier files had changed. We reproduced both with the CLI. Three regression tests failed on the original writer. The new writer rejects source aliases (same path, symbolic link and hard link), creates a complete edition in a temporary sibling and renames that directory into a fresh or empty destination. An identical edition is a successful read-only rerun. A conflicting edition, edited artifact or obstruction gets an explicit diagnostic. Staging failures clean up the temporary directory. This is an immutable-bundle policy; use a new output path for a revised source. The complete eight-test suite passed after the change. The initial five checks still passed unchanged.

## V3 · Read a shaping address on paper

The V1 print proof was rendered and viewed as two A4 pages in Chromium. The radial diagram had a seam marker but no round or stitch numbers and no paper-readable source references. Finding the last decrease required counting around R4 and consulting the JSON for the repeat occurrence.

The revised chart labels all six round starts and marks every fifth position at sample density, with sparser labels as density rises. A printable shaping index groups the two children of each increase into one operation and gives both parents of each decrease, the source position, and the nested repeat occurrence. The six-round example now has 15 individually indexed shaping events (12 increases and 3 decreases). The last row identifies 4.17 and 4.18 → 5.15 at line 8, column 11, outer occurrence 3/3. Two new tests failed on V2, then passed on V3. The full suite runs 10 methods.

The [PDF](visual/tidepool.pdf), [desktop capture](visual/desktop.png) and [page proof](visual/print-pages.png) were created by Chromium 156.0.8078.79 from the complete local HTML in an offline page. Opened and inspected both the on-screen capture and all rasterized pages. Page 1 ends with finishing instructions; page 2 fits the full labeled chart; page 3 includes the final row. To regenerate, install optional Playwright, Pillow and PyMuPDF with a local Chromium executable and run `python3 evidence/proof_print.py capture`. The normal compiler requires only Python. The map checks stitch arithmetic; physical cup dimensions have not been measured.
