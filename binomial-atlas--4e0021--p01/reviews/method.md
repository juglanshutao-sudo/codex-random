# Independent method and implementation review

Reviewer /root/winding (no P01 implementation role), 2026-12-01 UTC. The reviewed tree is binomial-atlas--4e0021--p01 at 93edb0227668d52384546c749cf17d6aac8d4e02. Linux x86-64, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8.

## Scope and independent results

I inspected atlas.py, study.py, the frozen design, evidence replay program, tests and README. For fixed acceptance counts a through b, differentiating the mass gives n times the difference of the two Binomial(n−1,p) masses at a−1 and b. Their ratio decreases across the open cell. Thus a minimum comes from boundaries or a constant cell. The code checks contiguity, restricts the outer sides to the target domain and distinguishes closed membership from both side limits. Empty and complete blocks are constant. I checked the width integral using the beta integral for each count and checked the rationalized Wilson expression by multiplying the subtractive quadratic root by its conjugate.

I rebuilt all six output files from the isolated Git subtree. They matched the retained bytes, including the chart. All six shipped tests passed and the evidence replay checked 31,812 candidates with maximum direct-summation discrepancy 9.1e−15. The method comparison used the same count model, nominal levels, closure, clipping convention, domain, and two nested grids throughout. The imported study constants and decision predicates match the frozen plan. The generator computes its answers from interval formulas and has no read path to reference results, scores or studies. Input is a fully enumerated Bernoulli model; no fitting or held-out observations are involved. The program inspects every designated condition, including those contradicting H1.

For independent agreement, I recomputed Wald directly, Wilson via the conventional centered score formula with statistics.NormalDist, and Clopper–Pearson by bracketing direct finite-sum binomial tail equations with scipy.optimize.brentq (absolute root tolerance 1e−15). At each sorted parameter cut, I summed the closed active counts. For each open cell I took its midpoint's acceptance set and evaluated that set at both boundary probabilities. This calculation uses no atlas functions. I checked consecutive counts on every open cell and rescored both grids with math.comb and math.fsum. Across all 108 summary rows the largest absolute deviations were 1.3212e−14 for the infimum, 8.7708e−15 and 7.3275e−15 for the two grids, and 1.5543e−15 for uniform mean width. The H1/H2/H3 decisions reproduce as false/true/true.

A collision stress case used n=1 Wilson with confidence 0.6826894921370859. At p=0.5 both singleton-count outcomes are accepted; either open side approaches coverage 0.5, while the closed point covers 1. The CLI also evaluated n=500 Clopper–Pearson at p=1e−309 without a nonfinite result.

## Commands and disposition

Executed from /tmp/p01-method-9pSSx4/input after the subtree extraction.

```sh
git -C /workspace/heliograph archive 93edb0227668d52384546c749cf17d6aac8d4e02:binomial-atlas--4e0021--p01 | tar -x -C /tmp/p01-method-9pSSx4/input
python -m unittest -v
python atlas.py study --output /tmp/p01-method-9pSSx4/new
diff -rq evidence/study /tmp/p01-method-9pSSx4/new
python check_evidence.py /tmp/p01-method-9pSSx4/new
python /tmp/p01-method-9pSSx4/independent.py /tmp/p01-method-9pSSx4/new
python atlas.py point --n 500 --method clopper-pearson --p 1e-309
```

The parent's full-tree path archive attempted to fetch an unavailable promisor object. Archiving the immutable project subtree directly succeeded. Fontconfig emitted cache warnings during chart generation and produced byte-identical output.

Disposition: accept the numerical method for the frozen 108 cases. No blocking method finding. One minor provenance issue: the header of docs/preregistration.md retains the preliminary directory name binomial-coverage-atlas. Keep the frozen text and add a dated mapping to the final directory alongside it. A numerical limit remains for coincidences or nearly equal quantities near machine precision at user-supplied levels, as stated in the project. Independent checking of external novelty and a cross-platform build are outside this review. Method, endpoints, thresholds or domain changes warrant rerunning the checks above.
