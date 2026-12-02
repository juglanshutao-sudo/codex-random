# P01 independent literature and research-question review

Reviewer `/root/transit`, 2026-12-01. I did not design or implement P01. I checked the interpretation of the preregistered comparison, its relation to prior work, two published examples, and its headline results. Revision `93edb0227668d52384546c749cf17d6aac8d4e02`, directory `binomial-atlas--4e0021--p01`, tree `c3d370964e7406637cbfb40f9c61dc7d819f39ba`. I archived that Git subtree in `/tmp/transit-p01-hLI6LU` because the top-level archive attempted to fetch an unrelated object from the partial clone. Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8 on Linux.

## Source and estimand checks

- Brown, Cai and DasGupta (2001), §2, Example 2 and Table 1, give 0.951 and 0.904 for the 95% Wald procedure with p=0.5 at n=17 and 18. The archived CLI returned 0.9509582519531251 and 0.9037475585937499. Their article also describes using 2,000 equally spaced probabilities for a plot. Distinguishing a plotting grid from a bound on the entire domain is a grounded, concrete research question. [Primary article, Wharton Faculty Research copy](https://files.core.ac.uk/download/pdf/132271468.pdf)
- Wang (2007), §2 Assumption 1, Remark 1 and Table 1, works with strictly increasing endpoints and explicitly excludes interval endpoints in the point-membership calculation. Table 1 gives 0.8366 at n=20 for Wilson 95%. The atlas gives 0.836588… (rounds to the table value). For the separate n=50 case the atlas reports a left limit 0.8375478661 with true closed-point coverage 0.9862892530 at p=0.0035392593. Wang prints 0.8376 at a rounded p of 0.0035. The difference of roughly 0.000052 is commensurate with differing precision for z/printed endpoints. This is a numerical benchmark and a precedent for the event argument. The atlas independently justifies the closed-interval treatment with cell-wise derivatives, which also covers the clipped Wald singleton cases outside the strict-endpoint assumption. [Primary article](https://www3.stat.sinica.edu.tw/statistica/oldpdf/A17n118.pdf)
- The Wilson score inversion and two-sided Clopper–Pearson tail inversion in the charter agree with the constructions described in the comparative literature. The original Wilson/Clopper–Pearson publisher pages were inaccessible in my session. I checked the operational definitions against the source code and comparative papers. The finite panel of specified grid sizes/domain bounds and its witness records are an appropriately limited contribution. No priority or exhaustive literature claim is established.
- The uniform-p integration weights in H3 give equal weight to each count-specific interval width by the beta integral. The threshold statements in H1 and H2 are deterministic panel criteria, with no sampling uncertainty and no claim over other grids or other sample sizes.

## Commands, inputs and observations

```sh
git -C /workspace/heliograph archive '93edb0227668d52384546c749cf17d6aac8d4e02:binomial-atlas--4e0021--p01' | tar x -C /tmp/transit-p01-hLI6LU
cd /tmp/transit-p01-hLI6LU
python atlas.py point --n 17 --p .5 --method wald
python atlas.py point --n 18 --p .5 --method wald
python atlas.py audit --n 50 --method wilson
python atlas.py audit --n 10 --method wilson --domain .05 .95
python atlas.py study --output /tmp/transit-p01-hLI6LU/new
python check_evidence.py /tmp/transit-p01-hLI6LU/new
cmp evidence/study/summary.csv new/summary.csv
cmp evidence/study/decisions.json new/decisions.json
```

Both comparisons exited 0. The replay covered 31,812 candidate events, 108 cases and maximum reported mass discrepancy 9.1e−15. Cache-directory warnings during plotting did not prevent output. The restricted n=10 Wilson example gave right limit 0.8931810375 and point coverage 0.9838314075 at p=0.9433178485. Parsing the six primary restricted Wilson rows gave coarse-grid thresholds met at n=5 and 10 only. The largest fine-grid optimism was 0.0021750381 at n=10. Separately averaging the raw `upper-lower` widths in `intervals.csv.gz` for each method/count group gave the four CP premiums 0.0407109201, 0.0217228786, 0.0113319275 and 0.0058331579. H1 fails, H2 and H3 meet their specified tests.

## Disposition

Pass on the specified question and literature scope. Small documentation correction suggested for V2: explicitly state Wang's open-interval convention and assumption in the README. Direct comparison of its printed p or literal endpoint membership to an atlas closed-point result can otherwise look contradictory. A second addition could use the Brown n=17/18 pair as a published off-panel regression. The preregistration also lists the older working directory `binomial-coverage-atlas`; a dated erratum beside the frozen plan can identify the registered directory without changing preregistered tests. Re-run literature checks only if procedures, witness semantics, or panel interpretation change. I have not certified every supported user-input combination.
