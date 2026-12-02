# How the width responds to a switch

Exploratory replay of the same switch tapes. Each row of [epochs.csv](epochs.csv) retains one uninterrupted 128-hold block for one population, seed and queue. The phase label describes the delays being inserted. Departures can still come from an older distribution, especially just after a switch.

![Adaptive bin widths by completed hold](widths.svg)

## Transition lag and maintenance

Lag counts completed holds from the insertion-law change through the first actual width increase (broad phase) or decrease (recovery). It measures the first response in the expected direction. Queue state carries across phases. A dash means the directional change was not observed in that phase.

| N | Seed | Broad lag | Recovery lag | Rebuilds | Nodes moved | Old slots scanned | Rebin key comparisons |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 32 | 11 | 128 | 128 | 4 | 124 | 128 | 69 |
| 32 | 23 | 128 | 128 | 4 | 124 | 128 | 68 |
| 32 | 47 | 128 | 128 | 5 | 155 | 160 | 85 |
| 128 | 11 | 256 | 128 | 4 | 508 | 512 | 348 |
| 128 | 23 | 128 | 128 | 5 | 635 | 640 | 354 |
| 128 | 47 | 128 | 128 | 5 | 635 | 640 | 348 |

Each old physical bin is visited once on each rebuild. A rebuild moves all N−1 pending nodes between the hold's pop and replacement push. The rebin comparison column is a subset of all key comparisons. Wall-clock measurement uses the ordinary queue in a separate run. No timing is attributed to individual phases.

## What each phase costs

Medians across the matched population–seed cases. Within a case, sum work and divide by the number of holds in that phase.

| Phase | Queue | Probes/hold | Comparisons/hold | Migrations/hold |
|---|---|---:|---:|---:|
| initial | heap | — | 11.53 | 0.00 |
| initial | fixed-1 | 3.03 | 0.92 | 0.00 |
| initial | fixed-8 | 1.25 | 1.67 | 0.00 |
| initial | fixed-64 | 1.03 | 8.27 | 0.00 |
| initial | adaptive-8 | 1.50 | 1.14 | 0.10 |
| broad | heap | — | 11.08 | 0.00 |
| broad | fixed-1 | 71.67 | 16.43 | 0.00 |
| broad | fixed-8 | 13.06 | 1.48 | 0.00 |
| broad | fixed-64 | 2.47 | 0.88 | 0.00 |
| broad | adaptive-8 | 2.93 | 1.34 | 0.05 |
| recovery | heap | — | 11.71 | 0.00 |
| recovery | fixed-1 | 6.89 | 1.47 | 0.00 |
| recovery | fixed-8 | 1.70 | 1.56 | 0.00 |
| recovery | fixed-64 | 1.09 | 4.95 | 0.00 |
| recovery | adaptive-8 | 1.28 | 2.50 | 0.23 |

## Matched fixed-width counterexamples

Each count compares adaptive to a fixed calendar on precisely the same case and phase. The last column counts cases with a strictly higher adaptive comparison count. It includes all comparisons made while rebuilding.

| Phase | Fixed width | Adaptive has more probes | Equal probes | Adaptive has more comparisons |
|---|---:|---:|---:|---:|
| initial | 1 | 0/6 | 0/6 | 6/6 |
| initial | 8 | 6/6 | 0/6 | 0/6 |
| initial | 64 | 6/6 | 0/6 | 0/6 |
| broad | 1 | 0/6 | 0/6 | 0/6 |
| broad | 8 | 0/6 | 0/6 | 3/6 |
| broad | 64 | 5/6 | 0/6 | 6/6 |
| recovery | 1 | 0/6 | 0/6 | 6/6 |
| recovery | 8 | 0/6 | 0/6 | 6/6 |
| recovery | 64 | 6/6 | 0/6 | 0/6 |
