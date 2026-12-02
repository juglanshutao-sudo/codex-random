# Press Trace independent rehearsal and print review · V1

**Verdict — findings to resolve.** The calculations and three supplied print packets reproduced. The print export can lose the timing of choreography, and its count formatter can collapse distinct score endpoints into a single displayed value. P13 owner to return both print triggers for independent recheck.

**Scope and version.** Reviewer /root/audit_beta, 2026-12-01, Linux x86_64, Python 3.12.14, archived press-trace--fadabdc2--p13 from 3a0571d7448f73ef2ef9317d8400727ceec403ed. I opened evidence/preview.png (SHA-256 e24d9432ed71236c59073b82d289889cdbee48940948f14171cdfc764d458d63) and saved the initial observations in P13-beta/first-look.md before reading the README, charter or code. I then inspected the source, examples, validation, provenance, actual SVG and PDF outputs. No project edits.

## Exercise, geometry and visual checks

```sh
python3 -B verify.py
python3 -B "$REVIEW/p13-probe.py" . ../p13-results
```

REVIEW is the sibling P13-beta folder. The probe copies its original inputs into the indicated temporary output, compiles packets, reopens JSON and SVG files and calls rehearsals through the public CLI. All commands exited zero. The tests reported agreement on 80 seeded paths with an independent continuous search, asynchronous crossing, parallel tie, endpoint case, exact threshold equality, invalid/missing data, refused overwrite and deterministic packets. On the original exchange, both Ada and Bo occupied (3.5,2) at count 3.5. After the provided rerouting, Ada occupied (3.5,3.5) at the same count. Reopened reports changed from one alert to zero, with minimum squared separation 225/109 at count 359/109. Unioning both performers' knot times and testing the clamped stationary point and endpoints of squared relative distance is mathematically sufficient for the specified constant segment velocities.

I rendered all six existing PDF pages using PyMuPDF and visually inspected them, including both circle packets' eight labels and the reblocked chart's triangular path. Each of the three files has two A4 landscape pages (841.89 × 595.28 PDF points). Audience orientation, arrivals, grids, calls and nearest-pair flags were legible. The original exchange has coincident route segments, for which opposite arrowheads and call text clarify travel. SHA-256 values for exchange.pdf, reblocked.pdf and circle.pdf were 48e5b9ce7a3b1f4963e78ec49b805c011a0d5d35d40b815226611dfcc9c684a6, e77ce26ebf8438e77ba67a71923f8c0e85554fedf06f07670221f53be65393e2 and 26cda8ca13bb9266df006b356186d55f8ff90d65883b7ee097b80b8efeb8457e. Physical printing and live rehearsal were outside this review.

## Findings

1. **Medium, printed timed route loses its count.** The probe creates two valid 0–8 scores with A's waypoint at (2,4), changing its count from 2 to 6 and keeping other performers' closest pair fixed. Both plate-001.svg files are byte-identical (bf476b06463d04a35c451026340a87298285b77699b0016b3b351a5885ac1829). At count 2, rehearsal places A at (2,4) in the first and (2/3,8/3) in the second. The printable handoff has a square where A turns but gives the captain no count for that turn unless the author duplicates the data in a prose note. Include performer, count and corresponding waypoint on the printed output, paginating detail if necessary. Verify the two handouts can teach their different timings.
2. **Medium, valid distinct counts print alike.** Compiling a one-count transition from 100000 to 100001 produces the header “COUNTS 1e+05 — 1e+05”. Five-significant-digit formatting in sheet.py also applies to called witness times. Retain distinguishable source counts in headers and use enough precision for the given interval in witness labels. The machine report for these inputs retains the distinction.

ChoreoVis documents the formation-planning and assessment workflow considered here. ChoreoRoom's developer listing and historical user review support looking at alternate routes between formations. Schwartz's educational lesson explicitly calls for written blocking/captain handoff, making the distinction between independently interpretable scores and missing timed marks material. I checked published material, without running ChoreoRoom or attending practice. [ChoreoVis](https://doi.org/10.1111/cgf.15104) · [ChoreoRoom](https://apps.apple.com/us/app/choreoroom/id1332273123) · [Schwartz lesson](https://learn.schooltheatre.org/wp-content/uploads/2026/01/Theatre-Educator-Pro_Lesson-Plan_Choreography-For-A-Musical_01-05-2020.pdf)
