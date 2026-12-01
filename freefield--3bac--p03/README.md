# Freefield

A trace-replay lab for contiguous allocation. Give it object lifetimes and a fixed arena. Follow each placement and expiration under address-ordered first fit and best fit, including the exact free space that preceded a rejected request.

In the fixed experiment, best fit reduced mean fragmentation rejections in all six workload/capacity combinations. The advantage ranged from 1.03 to 29.15 fewer rejections per 1,000 offered requests. It still lost on individual traces in every stratum. Two small examples let you inspect the cause in either direction.

## Run it

Python 3.10+ with the standard library. Tested with CPython 3.12.14 on Linux. Run in this directory.

```sh
python3 freefield.py replay examples/preserve-large.csv --capacity 11
python3 freefield.py replay examples/preserve-neighbor.csv --capacity 14 --ledger
python3 freefield.py generate phased --seed 12 --count 320 > trace.csv
python3 freefield.py replay trace.csv --capacity 96 --policy best --ledger > events.csv
python3 -B -m unittest -v
python3 -B study.py rerun
diff -r evidence/panel rerun
```

Use a fresh output directory for the study. The two files written by shell redirection in the third and fourth commands are your local trace and ledger. CSV input starts with `id,arrival,departure,size`. IDs are unique nonempty strings. Supply integer times satisfying 0 ≤ arrival < departure and an integer size ≥ 1. Empty traces with a header are accepted. Expirations at a tick run before arrivals, with input row order breaking ties within either group. Summary JSON counts requests, releases, ignored expirations and cumulative units accepted over the trace. A ledger address denotes the first unit of a half-open interval. An ignored expiration belongs to a request rejected by that policy.

## What to inspect

In the 11-unit fixture, request Y needs 6 cells. Both policies have 6 free. First fit's largest hole is 4, best fit's is 6. Request Z asks for 7 and both heaps lack capacity. The 14-unit fixture reverses the winner when a neighbor expires. See the [hand derivations](examples/CASES.md) and [complete 11-unit ledger](evidence/example-ledger.csv).

The heap stores maximal free intervals ordered by start address. Placement takes the low end and release merges touching neighbors. Equal-sized best fits use the lower address. Every offered lifetime exists before replay starts. Once policies diverge, departures act on each policy's own allocation state. No simulation is allowed to suppress a later offered request.

## Fixed-panel result

Each row covers 64 complete paired traces of 320 offered requests. Here Δ is the best-fit minus first-fit mean fragmentation rejections per 1,000 offers. W/T/L counts the seeds in which best fit had fewer/equal/more fragmentation rejections. Last columns include capacity rejections.

| Family | Arena | Fragmentation first / best | Δ per 1,000 | W/T/L | All rejections first / best |
|---|---:|---:|---:|---:|---:|
| Mixed | 64 | 3379 / 2827 | −26.95 | 55/4/5 | 4097 / 3903 |
| Mixed | 96 | 982 / 794 | −9.18 | 46/5/13 | 1028 / 867 |
| Mixed | 128 | 75 / 54 | −1.03 | 19/40/5 | 77 / 56 |
| Phased | 64 | 5261 / 4664 | −29.15 | 49/3/12 | 8212 / 8119 |
| Phased | 96 | 3589 / 3294 | −14.40 | 46/3/15 | 3997 / 3794 |
| Phased | 128 | 774 / 647 | −6.20 | 42/14/8 | 786 / 658 |

**Research label — supported within the stated scope.** The strict six-negative-means criterion held. In the 64-unit phased panel, best fit avoided 597 fragmentation rejections but experienced 504 additional capacity rejections, reducing total rejections by 93. The first change alone would overstate the admission benefit. Accepted-unit totals in the raw results count payload over all admissions, including short-lived objects.

The [prospective protocol](PROTOCOL.md) specifies the decision rule, inputs and three consulted reference works. The [per-seed results](evidence/panel/pairs.csv), [strata](evidence/panel/strata.csv) and [complete offered lifetimes](evidence/panel/traces.csv.gz) reproduce the decision. The trace archive has two leading fields, family and seed, followed by the four input fields. To select a single panel input, run the generator with its family and seed.

## Measured library trace and conformance

The [zlib transfer experiment](native/README.md) captures 240 actual internal allocations while 48 compression streams roundtrip their data. On the captured schedule both policies had zero fragmentation rejections at all three budgets. At 75% of observed peak requested bytes each also rejected 17 requests for lack of capacity. The measured schedule is outside the fixed hypothesis.

Run `python3 -B audit.py evidence/panel` to compare 491,520 event tuples against the occupied-cell oracle and reconstruct all 384 pairs from archived offered lifetimes. See the [iteration record](ITERATIONS.md) for the V0 hand check, complete study and transfer case.

## Scope and provenance

Freefield isolates a placement decision relevant to allocator researchers, educators and trace authors. The tests include a separately represented occupied-cell oracle, hand-derived reversals, tie rules, malformed CSV and full drain. Hole scans take linear time in the number of free intervals per event. Timings of this simulator cannot estimate allocator throughput. Capacity and fragmentation labels describe the particular request's pre-state. The exposed traces are open-loop. Feedback, alignment, object headers, multiple arenas, concurrent calls, growing heaps, compaction and allocator-local bins fall outside the model.

P03, batch 20261201-3bac1db6, category G, project owner agent p03. The code, generated streams and fixtures were written for this project, with no third-party code copied. Primary tools were Python, unittest, shell and source lookup. The code and original data in this directory use the [MIT license](LICENSE). Independent review and release records are maintained by the batch coordinator.
