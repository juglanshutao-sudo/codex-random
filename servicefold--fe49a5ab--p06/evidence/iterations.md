# Development and verification record

## V0 · feasibility

The hard case was whether stop order could disambiguate a plausible wrong-side match. Enumerating four two-candidate stop visits yields a raw nearest chain of 0, 12, 7, 20 m and a monotone chain of 0, 12, 15, 20 m with squared error 1. Run `python evidence/probe.py`; see [captured output](v0.txt). The real-data probe found 27 visits and 241 shape vertices in the dated HSL feed. This changed the target from a toy coordinate matcher to a reader for independent shape/stop tables with numeric sequences and scale-aware output.

## V1 · complete audit path

Implemented ZIP/directory ingestion, WGS84-to-local-plane projection, independent and sequence-constrained fitting, JSON/table outputs, configurable threshold/exit status and data validation. The ordered candidate search matched an exhaustive discrete oracle. Eight tests exercised the HSL excerpt, sparse/repeated sequence handling, a reversed nearest match, the dateline, repeated vertices, ZIP equivalence, unknown trip, and automation status. Run `python -B -m unittest -v`; see [record](v1-tests.txt), [HSL output](hsl.txt), [hairpin output](hairpin.txt). Independent review pending at V1.

## V2 · independent finding P06-1

Reviewer /root/p14 reproduced an artificial far-end match on the two-stop reversed single segment in V1 snapshot 4103c0b. The candidate optimum had 791318.136 m² error, even though the continuous solution at 555.975 m had 222558.226 m². [Signed investigation](review-v1.md)

Replaced finite candidate selection with segment-partition dynamic programming and bounded isotonic regression per contiguous stop group. Added a runnable [swapped-stop example](../examples/reversed/) and tests of the analytic pooled case plus 40 seeded, four-stop problems. The independent oracle enumerates every possible group mean and all nondecreasing assignments, without calling the production optimizer. V2 produced the analytic cost and matched every oracle. The original eight tests also passed. [10-test run](v2-tests.txt) · [CLI result](reversed.txt)

## V3 · audit declared distances

Added arbitrary-unit calibration between the shape's source distance values and geometric metres, including sparse anchors, bounds, incompatible anchors, missing data, declared reversals, and two separately reported distances. Stop declarations stay out of the geometric optimizer, allowing an independent discrepancy comparison. Streamed per-visit projection candidates to reduce memory. New mutation tests use nonzero origins, uneven scales, repeats, partial values and a reversed declaration.

Ran the normal CLI once on the full HSL production feed and once on the reduced redistributable fixture. All 27 rows and 241 calibration anchors produced byte-identical JSON. The full-archive digest, commands and output digest are in the [full-feed receipt](full-feed.txt). [14-test run](v3-tests.txt) · [Final report](hsl.json)

P06-1 is corrected in the owner build. The independent reviewer performs the closure check on the frozen V3 snapshot. Remaining scope limits are the local projection, the ambiguity of geometrically identical passes, and quadratic worst-case work in the selected trip's stop count.
