# P05 · Independent implementation, craft workflow and export review

Reviewer /root/p04, independent of the P05 design and implementation. Review snapshot on 2026-12-01 UTC, CPython 3.12.14/Linux. Relevant V1 file hashes (SHA-256) are pooling.py f10b80d01ce777faebb17c63c4d58cc955bdaf3a3d073c828089ee61d29b805f, test_pooling.py 6552c81a95f8002071e7b1d874096f63de823be5e6d618434a21431fea227f35, examples/heather.json 20cb8b6bd3973f929b93bfaa195950444a564dca931fe644848478572194f97a. I copied these artifacts and fixtures out of the project before running checks.

## End-to-end forecast

```sh
python3 -B -m unittest -q
python3 -B pooling.py plan examples/purple-green.json
python3 -B pooling.py plan examples/heather.json --format json -o new-plan.json
python3 -B pooling.py open new-plan.json --format csv -o new.csv
python3 -B pooling.py open new-plan.json --format svg -o new.svg
inkscape new.svg --export-type=png --export-filename=heather.png --export-width=720
```

Six tests passed. The 68-stitch purple-green cycle predicted 136 stitches at 100% alignment, 137 at 97.08% and 135 at 97.04%. The 24-row heather fixture selected 37 stitches, flat with row 1 starting on the right. Reopened CSV (b117b71873ec91c947bf405a05ccd95d8130f295d3034bc2a63cd1e0c9f49a21) and SVG (d7bf1f964d9775a7994a32a857ed8de713dad99e29f979741187ecce6ff31643) matched the archived exports bytewise. I opened its actual Inkscape PNG render. The selected width and alignment, four-colour legend, boundary slash and tension dot are visible; the first row is at the bottom. [Rendered V1 Heather export](assets/P05-v1-heather.png)

## Independent analytical oracle

I generated 24 independent fixtures combining both row modes, both first-row directions, shifts −2 / 0 / +2, and stitch use 0.6 / 7.75. The runs were F0.4,F0.5,H1.1,F0.6, so there are only two actual colour changes per period, at 0.9 and 2.0. Each fixture used 6 rows, widths 4–6, after-row use 0.3, offset 9.9, and ±2% scenarios. These expose a large offset, same-colour seam, adjacent same-colour sections, overlapping several periods within one stitch, and both shift signs.

Computing with fractions, for physical column c, zero-based row r and width w, set i to c if working left-to-right and w−1−c otherwise. Flat rows alternate direction. Stitch start is 9.9+r(wu+0.3)+iu for scenario use u; the midpoint modulo 2.6 is H precisely in [0.9,2). A boundary is strictly inside if a translated 0.9 or 2.0 lies strictly between start and end. For each consecutive row, count midpoints matching the previous row at shift, wrapping only in round mode. Compare each three-scenario grid to the freshly exported CLI CSV, and each reduced match fraction to its saved plan's ranking. All 6,480 predicted colours, 2,160 nominal split/work indices and 216 score fractions agreed. This is a synthetic algorithm check; it does not establish a physical yarn's tension stability.

## Correction requested

**P05-R1 · SVG truncates valid names.** Set name to 72 W characters and every palette name to 24 W characters on the Heather fixture. The planner accepts these strings. The rasterized exported SVG cuts off the title and overlaps the first and second legend labels, with the last label extending beyond the canvas. [Observed V1 render](assets/P05-v1-long-labels.png)

Owner /root/p05 should layout the names for the accepted lengths and preserve their full content in the printable export. Recheck at the declared maxima and inspect the actual render, including normal-length labels. The fabric recurrence, width ranking, serialization and checked moderate-length export pass V1. Final export disposition is pending the correction and independent re-render.

## V2 independent export recheck

Reviewed pooling.py SHA-256 2df2e827423caca422aeafa4913c3f27e5fb9b0aaf8d76b05e242615daa3782e. I reran both SVG exports from the original test inputs and rasterized both with Inkscape. At the 72-character title and 24-character palette maxima the corrected chart has three complete header lines, four distinct full-length palette rows, and visible footer. Ordinary Heather still presents all four names compactly. P05-R1 is closed. [Re-rendered maximum-label chart](assets/P05-v2-long-labels.png)

## V3 independent calibration recheck

Final pooling.py SHA-256 664f781c99aaeba0bd07b8348ff1a30ff8f7c97bc57316d7d24151a0717108ca. I opened the original V1 saved project with the new binary and its CSV still matched. Nine tests passed. The original 6,480 colour/216 score checks passed on this source.

`python3 -B pooling.py fit new-plan.json examples/heather-observations.csv --format json` gave the interval [528/307,11678/6785) with 6 of 12 observations matching the nominal 1.71. For an independent verification I partitioned the whole tension domain at translated dye boundaries for every observed stitch. For each boundary and one interior point between each consecutive boundary I directly evaluated the physical midpoint modulo period and compared all observed symbols with the CLI's reported interval membership. This checks exact endpoint inclusion; the midpoint equations are affine in consumption and colours are constant on the open intervals.

The Heather fixture passed all 71 probes. On F0.4,H0.5,F0.3 with nominal use 2, ±35%, width 4, row overhead .6, offset .2, observations (1,2,F), (2,3,H), (7,1,F), I tested four combinations of row mode and start direction. The answers contained 8–11 disjoint intervals per case and all 944 additional boundary/interior probes passed. A zero-variation fixture returned a closed singleton, and inverting the first required colour yielded an empty result with first conflict exactly at row 1, column 2. These seven independent runs covered 1,017 tested values, including exact ties and absent solutions. Calibration, backward-open, fabric forecast and chart export pass the final independent review. Real handknit agreement has not been measured.
