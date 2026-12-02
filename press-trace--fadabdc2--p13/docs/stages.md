# Development record

## V0 · Between-count falsifier

Goal: establish whether an exchange can be missed at every whole count. The executable one-dimensional exchange uses paths x=t−1 and x=6−t, y=2, counts 1–6. An independent algebraic equality produces t=7/2. Ran `python3 -B probes/v0.py`. Whole-count gaps were 5, 3, 1, 1, 3, 5 m. At count 3.5 the gap was 0 m and both centers were at (2.5, 2). The 0.75 m threshold separates sampled and continuous decisions. [Recorded result](../evidence/v0.json)

## V1 · Author, reblock, call and print

Implemented the versioned score, strict checks, fractional counts, per-performer timed waypoints, exact pairwise segment projection, rehearsal queries, separate machine and print exports and three working examples. The source-grounded eight-dancer input encodes published CALLERLAB timing. Original exchange and edit give reproducible before/after reports. Initial workbook design uses numbered landings and directed, metre-scaled traces adjacent to the full-cast witness. Even printed in grayscale, numbered arrivals and a labeled nearest-pair readout remain available.

Ran `python3 -B verify.py`: 80 generated piecewise trajectory pairs compared with independent continuous ternary search on common intervals; all distances agreed within 1e−8 m. Also passed asynchronous line crossing, co-moving tie, end contact, threshold equality, invalid route/schema handling, 3 score recompiles and 6 XML parses. Outputs matched the committed packet fixtures byte for byte. Regenerated all six vector pages as three A4 landscape PDFs with Inkscape and PyMuPDF and confirmed their page bounds and text. Inspected the actual raster image of the exchange sheet. The planned stage pathway is an assumption and there is no observation of live practice.

## V2 · Repair the two independent print findings

The independent V1 reviewer supplied two scores whose only difference was A’s time at (2,4). Reproducing the original probe returned identical SVG hashes. It also reproduced the header that displayed both 100000 and 100001 as 1e+05. [Independent review and initial observations](reviews/P13-beta.md)

The map now annotates sparse waymarks with performer number and exact count. Detailed performer rows carry every count and coordinate even on dense routes. Authored counts are printed in exact decimal notation. A nonterminating calculated witness is labeled as an approximation with twelve decimal places, or as a small offset if that rounding would put it on an endpoint. Re-ran the reviewer’s original probe. The early and late maps now differ, their mark labels read 1 @ 2 and 1 @ 6, and the high-count map reads 100000 — 100001. The calculated center positions still match the historical review. [Owner reproduction after correction](../evidence/review-replay.txt)

## V3 · Individual rehearsal cards and real print export

Schwartz’s captain-handoff requirement led to separate cast cards that can be distributed at rehearsal. Each performer has a time-ordered itinerary with the exact mark, arrival picture, travel direction and segment pace. A stationary segment is explicitly called Hold. The CLI exposes the same route through `calls`. Public `compile --pdf` now writes a standalone A4 packet, preserving stage-map order followed by each performer’s complete run of pages.

Ran `python3 -B verify.py` and `python3 -B verify_print.py --save-evidence`. The latter invokes the ordinary CLI, renders actual PDFs and independently reads count, x and y from each table cell through PyMuPDF. The 64-waymark limit gives Lee 66 calls including endpoints across six cards in an eight-page packet. All 66 triples match the original score and Paz’s second row reads Hold with zero pace. The same test reads back the count-2/count-6 cards, 100000/100001 endpoints, and a calculated witness one third of a nanocount after 100000. All words fit the page bounds of the long book. Inspected the rasterized Ada card and Lee's fourth card. [Long score PDF](../evidence/long-route.pdf) · [Ada's printed card](../evidence/call-preview.png) · [Checks](../evidence/verification.txt)

The minimum remains one closest approach per pair per transition. Distinct excursions below threshold during one transition are not enumerated. Print checks cover A4 files and text placement; live cast trials and physical printer output have not been measured.
