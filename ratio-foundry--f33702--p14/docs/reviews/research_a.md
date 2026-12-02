# P14 independent final indexed-search review

Reviewer `/root/research_review_a` did not implement P14. On CPython 3.12.14/Linux, I reviewed the frozen final `24bbf316074587198b45799b969ba3c574c57518`. I ran `python -B -m unittest discover -s tests -v` (10 passed), and re-ran the prior independent ordered-physical-permutation CLI oracle on this revision. Its five stored/input jobs, tie counts, infeasibility, signed-speed CSV round trip, malformed-input and budget-exhaustion checks passed.

For the new five-stage workflow I wrote a separate exhaustive search that uses all disjoint combinations of the distinct physical driver/driven parts and integer cross multiplication. It imports no author code, uses neither the new pruning/index nor the allocation-count dynamic program, and reads the actual CLI JSON. `python research_a_probe.py <P14 directory>` visited 3,090,236 feasible allocations from the 16-part workshop. The observed minima and complete tie counts were:

| Stages | Allocations | Best relative error | Number of optimal allocations |
| --- | ---: | --- | ---: |
| 1 | 240 | 107/27027 | 1 |
| 2 | 10,920 | 127/490490 | 1 |
| 3 | 160,160 | 127/490490 | 44 |
| 4 | 900,900 | 127/490490 | 332 |
| 5 | 2,018,016 | 1895/8444007 | 2 |

Every best ratio, count, selected witness and Pareto flag matched. The five-stage ratio is 87808/59049; this is the first stage count meeting the 1/4000 threshold. Stages 3 and 4 have the same best error as stage 2 and are correctly excluded from the frontier. The evidence supports finite-stock kinematic selection. Gear mounting geometry and manufacturing were outside the implemented model. No unresolved final-search finding.
