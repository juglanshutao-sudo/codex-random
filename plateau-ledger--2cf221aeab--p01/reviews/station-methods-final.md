# Station Influence / final methods retest

Reviewer `/root/methods`, replacement charter 1122. I extracted the project from `394a7fe25a5384883602f8acb0c05f0b85d2a72e` and compared it with the private checkout from the V1 review at `5e5a9a6f9b822480c245aed0b14d6ac0c725a77f`. **Accept. The V1 selected-station storage observation is closed.**

## Exact scientific results

From the frozen project I ran `./verify.sh` and `PYTHONPATH=. python /workspace/reviews/P01/station-methods-check.py`. Both exited 0. The independent rational max–min reference and bounded partition minimizer matched every registered case and winner set. There were 167 errors above tolerance in 2,430 deletions, 739 deletions with no surviving fit change, and 23 data sets with changed winner sets out of 486. The worst error was 2. The two CSVs and summary JSON were byte-identical between the two revisions. The new in-panel witness deletes all four observations at station 3 and exposes a local error of 2.

## Modes and output types

I invoked `ledger.py influence INPUT`, `ledger.py influence INPUT --summary`, and `ledger.py influence INPUT --station X` for every available X on 19 datasets. The inputs included heterogeneous replicates, all ties, cancellation, mixed signs, a score near the 1e−12 boundary, largest binary64 readings, the least positive subnormal and signed zero. All 99 summary or selected outputs equaled the corresponding field projection of the full matrix when compared as typed JSON serializations. Every full and selected CLI output also matched its V1 output byte for byte. This comparison covers strings used for extreme exact magnitudes, standard numerical fields, Boolean tie flags, rank order and survivor rows. Supplying both selector options returned exit 2 as documented.

## Independent memory measurement

Each entry below is the peak Python allocation in bytes from a fresh process using `tracemalloc.start()` immediately before `ranking`. The identical inputs had K stations at x=y=0,…,K−1; the selected station was x=K//2.

| K | V1 selected | V3 selected | V3 summary | V3 full |
|---:|---:|---:|---:|---:|
| 64 | 614,527 | 107,479 | 79,655 | 1,761,567 |
| 128 | 2,284,159 | 221,143 | 163,623 | 6,937,375 |
| 256 | 8,798,167 | 436,567 | 319,463 | 27,565,943 |

At K=256 the selected view used about 20 times less traced memory than V1. It retained 255 survivor records, the summary retained zero and the full matrix retained 65,280. Source inspection confirms that `evaluate` releases unrequested per-deletion comparisons, preserves the exact Fraction arithmetic, and keeps only the summaries and requested detail rows. Selected/summary storage grew approximately linearly across this test; the measured full matrix grew quadratically. All modes continue to perform a full refit for every deletion, so the storage change leaves the quadratic count of arithmetic operations in place.
