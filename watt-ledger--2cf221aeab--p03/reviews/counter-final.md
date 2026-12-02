# P03 final reproduction and counterexample review

**Pass. No open finding.**

Reviewed batch 20261201-2cf221aeab, commit `bab0dd95c8352c6e79703f3f67947645b3d53fc8`, via fresh `git show REV:path` extraction into a private directory. Python 3.12.14.

`./verify.sh` exited 0. The optimized dynamic program regenerated the entire published domain and report with byte-for-byte equality against its current evidence. My independent `counter-check.py PROJECT_DIR` retested all 3,375 input rows using feasibility of integer frontiers under each candidate error bound. Both policy peaks, the offline optimum and the oracle peak matched in every row. Exactly 3,213 sequences tied and 162 incurred a debt-policy gap of 1/4 Wh.

I separately generated 190 additional sequences (seed 20261202), varying period count from one to five, account count from two to four, and weights across {0,1,2,13,29,89}. Each period was multiplied by a separately sampled common factor from 1 through 10,000. I enumerated every eligible award path and recomputed exact rational prefix deviations. All 190 reported optima and their returned witnesses achieved the enumerated objective. The earlier tie-free four-period CLI witness still gives 8/11 Wh online and 7/11 Wh offline, with 15 inspected transitions. The pruning bound derives from an available feasible debt path and preserves ties at the bound. No change to the original research verdicts.
