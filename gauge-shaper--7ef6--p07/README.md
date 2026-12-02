# 针数放码簿 · Gauge Shaper

Make a check-off worksheet for one flat, linear sleeve panel from a blocked swatch. Pick a cast-on and finish that each fit a motif and stay within your width tolerance. Every row lists its face, action and resulting count.

## At the worktable

Use Python 3.10+ in this directory. No dependencies or network. Wash and block the swatch as for the garment. Measure the stitch and row counts across an interior rectangle. Copy examples/sleeve.json and fill in its fields.

- Use one unit (cm or in) for all lengths. Enter panel widths, including borders and any chosen ease or seam allowance, and the section height. Tolerance is an absolute allowance per width. Decimal strings and exact fractions such as "25/8" are accepted.
- Set repeat to the horizontal motif size and border to the **total** stitches outside the motif. Each endpoint must contain at least one full repeat. Intermediate rows can contain partial motifs.
- Set edge to both, left or right, and amount to stitches changed **per active edge** per event. Left and right refer to the fabric as viewed on its right side. Row 1 is RS. Legal accepts all, odd (RS), or even (WS). First_plain and last_plain are counts of reserved rows at each end (lowercase field names). All fields are required.
- Run the worksheet, cast on, work rows in order and check the live count after each shaping row. Choose the actual increase/decrease technique and partial motif treatment for the fabric. The cast-on and bind-off are outside the numbered rows.

```sh
python shaper.py --help
python shaper.py examples/sleeve.json
python shaper.py examples/decrease.json --json
python shaper.py examples/parity.json --json
python shaper.py examples/capacity.json
python probe.py
python verify.py
```

Exit codes 0 (worksheet), 1 (infeasible within declared constraints), 2 (input error). JSON preserves exact lengths as fractions. Text rounds displayed dimensions to three decimals. The cm example yields 20→26 stitches over 24 rows, finishing 1.5 cm below target. A 20→32 finish gives the same total error; the smaller finish wins the tie. Each reserved end must individually fit the section. Overlapping end reserves are permitted and leave every row plain. The parity example forces 20→29 with paired increases, which cannot give a nine-stitch change. The capacity example allows only one shaping row for six required increases. Consider changing the specified tolerance, row restrictions, height or shaping method and rerun.

## Why the schedule exists

Round height × row gauge to the nearest row, half up. Find the inclusive endpoint bounds in the tolerance window for each motif lattice. For each cast-on, reachable finishes must differ by a multiple of both the repeat and the event step. Intersect this arithmetic progression with the direction of taper and the number of legal rows times the event step. Equality is allowed for a small taper within tolerance. For each start, only the two candidates bracketing ideal finish (clamped to the interval) can minimize absolute finish error. Minimize combined absolute width error, then worst width error, start error, cast-on and finish in order. Ineligible pairs are excluded before ranking. At most 100,001 cast-ons, 100,000 rows and numeric field values up to 100,000 are supported.

For N legal rows and K actions, use zero-based indices floor((i+½)N/K), i=0…K−1. These are distinct and adjacent gaps differ by at most one eligible slot. Empty schedules skip this calculation. Replay from cast-on to finish with signed increments. Insufficient row capacity, incompatible endpoint residues/direction and empty motif windows yield distinct certificates. Bounds in a certificate are inclusive total stitch counts (including borders) at either end of each window, with reversed bounds denoting an empty window.

## Need and references

Observed 2026-12-01 in the public calculators. These sites describe established knitter workflows. Integrating several steps into one checkable worksheet is a design inference. No user study or physical sleeve fitting has been performed.

- KnitGauge asks for a washed and blocked swatch, handles multiple-plus-offset sizing and separately spaces shaping rows. Here the choice of endpoint includes row availability. https://knitgauge.app/
- Heather Storta offers swatch-to-cast-on/row conversion and within-row spacing with selvedges. This tool addresses between-row tapering. https://heatherstorta.com/resources-2/knitting-calculators/
- EU Studio offers a gauge converter and a sleeve shaping calculator, including a 12-increase/90-row spacing example. This worksheet couples counts to dimensional tolerance and endpoint motifs. https://www.eustudio.org/knitting-calculators

Reference sites retain their respective rights. No external pattern, source code or images were imported. All input examples and tests are original synthetic measurements. Uniform blocked gauge, linear taper, single section, one event per eligible row. Stretch, curved shaping, physical feasibility of a particular stitch technique and full motif charts need designer judgment.

## Development evidence

V0 conjecture and risk list in evidence/V0.md, original replay in probe.py and raw results in evidence/v0.txt. V1 adds rational width selection, row constraints, end-to-end CLI, certificates, original examples and replay verification. See evidence/ for deterministic outputs and the verification run. Remaining issue: synthetic count validation cannot establish garment fit.


### V2 and V3 · 2026-12-02

The [independent V1 review](reviews/v1-practice.md) reproduced an overlong reserve returning a worksheet and an ambiguous certificate unit. V2 rejects each reserve longer than the section; the union of valid reserves may cover the whole panel. Both certificate formats identify the bounds as total stitches including borders. See evidence/v2.txt for the reserve regression and text certificate.

V3 computes the smallest height extension for a row-capacity failure. It keeps both reserved ends, parity, width tolerance and edge technique. Locate the first eligible row after the leading reserve, advance to the last needed event in steps of one or two, then append the trailing reserve. In the capacity fixture, change height from 2 cm to the exact suggested fraction in evidence/capacity.json and rerun. A size exceeding the input range is flagged. Width and parity failures have no height repair. Successful plans report the maximum absolute error against the straight line joining the **requested** widths, measured at cast-on (row 0) and after every row; ties report the earliest row. The scheduler spaces events across eligible rows; it does not explicitly optimize this contour statistic.

Run python verify.py for the V1 comparisons, V2 reserve regressions and V3 checks of all intermediate section lengths, suggested height re-entry, and independently reconstructed contour deviations. Remaining limitation: row-end positions approximate a continuous fabric contour.
