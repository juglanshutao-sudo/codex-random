# P04 final independent reproduction

Reviewed Git archive e92c0eba53051722d9f3edfded68fc2830302f75, 2026-12-02. The reviewer implements P15 and did not write P04.

Ran `python -B -m unittest -v` (5 passed) and `python -B tickwheel.py bench --out ../new` with default repetitions on a clean export. The rerun produced 120 whole-run rows, 600 individual timings and 720 phase-window rows. I compared CSV rows with a separate Python aggregation and verified the ordered trace hashes for all 24 workloads using a sorted list, bisect insertion and explicit final drain. All five queue digests in each workload agreed. No equality of wall timings was assumed.

`sha256sum new/counts.csv tickwheel--13021313--p04/evidence/{full,current}/counts.csv` returned 31ea86b0006ccf6064f6eb5e1d1819e34bf4f72040ed59bc2545f8ea714efdd7 for all three. The rerun and current epochs CSV both hash to 3a64d098e59e33bbd3a4d670f2d9d57724faccc3ff7528ccf53b149688d1c157. The transition report was byte-identical.

For each switch case and engine I checked contiguous 128-hold windows, shared widths at adjacent endpoints, 6/12/6 windows in initial/broad/recovery order, and equality between summed windows and whole-run probes, comparisons, fallbacks, rebuilds and migrations. Across all 720 rows each rebuild charged N−1 migrations and N slot visits, and rebin comparisons stayed within the whole comparison count. In population/seed order the full adaptive/fixed-8 probe ratios were 0.32812, 0.28202, 0.28224, 0.31143, 0.28374, 0.27467. Migration totals were 124, 124, 155, 508, 635, 635. The six ratios use the full hold stream, as now stated on the report and figure.

I reaggregated the raw windows and paired by seed, population, phase and width. Counts below give cases with more adaptive probes / more adaptive comparisons, out of six (zero ties in probes throughout).

| Phase | Width 1 | Width 8 | Width 64 |
|---|---|---|---|
| Initial | 0/6 | 6/0 | 6/0 |
| Broad | 0/0 | 0/3 | 5/6 |
| Recovery | 0/6 | 0/6 | 6/0 |

**Verdict: pass within the finite, predeclared six-tape scope.** The exploratory phase analysis now exposes the disadvantage against width 64 and the initial fixed-8 probe cost. Physical node moves, slot visits, comparisons and timings have separate units. Nothing in this reproduction establishes a production speedup or a general queue bound.
