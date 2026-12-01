# Build record

## V0 · Boundary probe

Question: can a net-zero change still identify a misplaced increase? With four old tops, an increase followed by a decrease and a single leaves four new tops. The first two must both point to 1.1, and the third must point to both 1.2 and 1.3. The final lateral edge must return to 2.1. A sum-only validator accepts moving the increase anywhere. The ordered cursor plus an explicit cyclic successor exposes the difference. Run `python3 evidence/probe.py` and compare with `evidence/v0-trace.txt`. V0 exercised the graph alone; source text and printable output remained to build.

## V1 · End to end

Implemented the grammar, bounded lazy expansion, both graph directions, cyclic successors, per-instance source coordinates, release diagnostics, SVG/HTML/plain text/JSON exports and the original cup study. `python3 -m unittest discover -s tests -v` runs five test methods including malformed sources, both marker failures, nested occurrence provenance, hand-calculated parent IDs and real CLI exports. `python3 evidence/external_check.py` checks a short published two-round input. `python3 stitchround.py examples/tidecup.round -o demo` gives counts 6, 12, 18, 18, 15, 15. The two malformed files in examples exit 2 and their captured error text is saved alongside this report. Remaining comparison gap: the circular map shows topology well at modest counts but paper users have to count around the ring to locate a particular address.
