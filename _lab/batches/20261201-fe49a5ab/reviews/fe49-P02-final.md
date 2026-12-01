# Calibridge · independent V3 recheck

Reviewer /root/p09 (V1 reproduction), 2026-12-01 UTC, CPython 3.12.14. Reviewed immutable archive 2e5dec9c1106821b6a24106ce6604bc433942902. Reassessed the provenance, endpoint interpretation, small-repeat reporting and fresh confirmation concerns raised by all three independent reviewers.

From the repository root, extracted `git archive 2e5dec9 calibridge--fe49a5ab--p02` into /tmp/fe49-p02-final-by-p09. Commands in the extracted project:

```sh
python -B -m unittest discover -s tests -v
python -B calibridge.py run --out ../original
diff -rq evidence/main ../original
python -B decompose.py ../original > ../decomposition.csv
python -B decompose.py ../original --per-seed > ../decomposition-seeds.csv
cmp ../decomposition.csv evidence/decomposition.csv
cmp ../decomposition-seeds.csv evidence/decomposition-seeds.csv
python -B calibridge.py run --seed-start 4100 --seeds 64 --out ../new64 > ../new64.txt
cmp ../new64.txt evidence/confirmation.txt
python -B calibridge.py run --sizes 32 --seeds 2 --test-size 2 --out ../two
python -B ../check.py
```

11 tests passed. Default four data files and both decomposition CSVs (34 means, 1088 per-fit rows) matched their archived counterparts byte-for-byte. The prior counterexamples and stable main analysis remain reproducible. The default 32-repeat analysis retains intervals. Every one of 45 two-repeat contrasts retained its estimate and MCSE, with both interval cells empty. All five displayed rows explicitly say “insufficient repeats for normal approximation.”

Independently indexed fresh stable/1024 trials by seed and method, paired PAV−identity and compared all 64 differences to the published confirmation CSV. All match. Mean −0.0114757578, approximate 95% interval [−0.0116398963, −0.0113116193]. Seeds 4100–4163 are disjoint from the V1 seeds. Git ancestry confirms that the plan 7d14979 precedes outcomes d4d3bf3, which precedes 2e5dec9. The README accurately records that original V1 design and outcomes shared their first commit.

Independently computed 32 folded/1024 PAV fits from grouped counts using exact rational interval averages and the isotonic max–min characterization, without importing the project. Grouped identical forecast probabilities, derived each group's conditional truth and independently accumulated the two errors. Exact rational decomposition held on all 32 fits. Floating discrepancies from the published components were under 1e-14. Means: squared reliability error 0.0010968183, lost resolution 0.0461790845. The README now identifies Brier as the primary outcome and explains the distinction through the folded example. The constant predictor example and decomposition unit tests cover the original literature concern. All three review findings addressed. Conclusions remain confined to this synthetic distribution and the two original sample sizes.
