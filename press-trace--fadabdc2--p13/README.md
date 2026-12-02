# Press Trace

A dance captain can edit named formations, call positions on a fractional count, and print a transition packet for rehearsal. Press Trace finds the closest simultaneous approach for every pair on every transition, including meetings between whole counts.

![Stage plot of the exchange and count 3.5 meeting](evidence/preview.png)

[Print the original score](evidence/exchange.pdf) · [Print its reblocked version](evidence/reblocked.pdf) · [Eight-dancer circle study](evidence/circle.pdf) · [64-waymark call book](evidence/long-route.pdf)

## Run it

Python 3.10 or later, standard library. Tested with CPython 3.12.14. From this directory run:

```sh
python3 -B press_trace.py compile examples/exchange.json exchange-packet
python3 -B press_trace.py rehearse examples/exchange.json --count 3.5
python3 -B press_trace.py rehearse examples/exchange-reblocked.json --step 0.5
python3 -B press_trace.py calls examples/exchange-reblocked.json Ada
python3 -B verify.py
```

The compile command creates a fresh directory containing printable A4 landscape SVG pages, a self-contained browser print booklet and a JSON report. Open `exchange-packet/booklet.html` to view all sheets, then use the browser’s print command for A4 landscape with zero margins and no page headers. Stage maps come first, grouped by transition and by eight performers per sheet. They are followed by detachable performer call cards in cast order. Each has up to twelve rows. The initial score produces one pair-transition alert. At count 3.5 Ada and Bo both stand at (3.5, 2). In the edited score Ada passes through (3.5, 3.5) at the same count. Her nearest approach to Bo is now 1.437 m at count 359/109, above the score's 0.75 m threshold.

## Call a route from paper

Give Ada her card from the reblocked packet. She starts at (1, 2) on count 1, reaches (3.5, 3.5) on count 3.5, lands at (6, 2) on count 6 and opens to (7, 1) on count 9. The card shows the direction into each mark and the segment’s average metres per count. A repeated coordinate produces a Hold with pace 0. Counts and coordinates are exact source decimals. Pace is rounded to three significant digits. The `calls` command returns the same itinerary as JSON Lines, with exact decimal strings for the three authored fields.

![Ada's printed call card](evidence/call-preview.png)

For a standalone PDF, install Inkscape and PyMuPDF, then run:

```sh
python3 -B press_trace.py compile examples/long-route.json route-book --pdf
python3 -B verify_print.py
```

Open `route-book/booklet.pdf` and select A4 landscape, actual size. In this eight-page example, page 1 gives the stage map, pages 2–7 cover Lee's 66 calls and page 8 is Paz's hold card. The optional print check reopens generated PDFs and reads the actual PDF text for every count and coordinate. [Sample PDF](evidence/long-route.pdf)

## Write a score

Copy [the source score](examples/exchange.json) and edit it as UTF-8 JSON. Stage coordinates are metres. Looking from the audience, the downstage-left corner **of the drawing** is (0, 0), positive x goes across the page to the right, positive y goes upstage. Stage left/right in a performer’s vocabulary depend on facing. Counts are absolute and may start at zero or one. A picture's `note` cues its outgoing travel. `via` belongs to the picture you leave. Each row is [absolute count, x, y]. Assign only the performers taking detours. See [Ada's complete edit](examples/exchange-reblocked.json).

```json
"via": {"Ada": [[3.5, 3.5, 3.5]]}
```

The root needs `format` equal to `press-trace/1`, `title`, `stage_m` as [width, depth], a positive `clearance_m`, `cast` as a list of 2–24 unique names, and 2–256 increasing `pictures`. Each picture requires `name`, `count`, and `positions` mapping every cast member to [x, y]. A track holds if successive positions match. Intermediate points must be in time order and strictly between neighboring pictures; 64 per performer per transition are supported. Coordinates lie inside the closed stage. Counts span 0 to 1,000,000 and dimensions span up to 1,000 m. Use at most nine decimal places. Existing packet directories are protected on subsequent runs. Use a new output path for each version.

## Interpret the witness

On each pair's combined sequence of waypoint times, the relative position varies linearly. Press Trace minimizes squared distance over each common interval and compares exact rational results, including interval endpoints. A tie goes to the earliest count. The machine report includes both positions, exact rational count, exact squared metres, approximate distance in metres, and a flag for strict separation below the chosen threshold. Equality clears that test. Printed stage maps feature the closest pair for the whole cast. The report lists all pairs. An approximate witness count carries ≈ on paper. The exact rational value is available under `exact_count` in the report.

Centers follow the declared timing exactly. The score has no information about posture, arm reach, deviations during live rehearsal, elevation or music. The threshold belongs to the author. A single minimum per pair and transition can summarize multiple meetings. Numeric count queries and regularly sampled rehearsal frames both remain available for inspecting a path.

## Evidence and provenance

[Verified needs, sources and design comparisons](docs/charter.md) · [Source facts and example construction](evidence/provenance.md) · [Milestones and checks](docs/stages.md) · [Full report for the edited score](evidence/reblocked/report.json)

Web search and primary-source reading informed the examples. Local Python, exact rational arithmetic, seeded oracle checks, XML parsing, Inkscape 1.4 and PyMuPDF 1.26.6 produced the checks and print evidence. The optional `python3 -B probes/print_evidence.py` regenerates the evidence PDFs from the checked-in SVG plates with the last two tools. There are no external assets or services at runtime. The sample code, coordinates, names and layouts were created for this project. Source publications and product listings retain their respective terms. The existing repository license governs original contributions where applicable.

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
