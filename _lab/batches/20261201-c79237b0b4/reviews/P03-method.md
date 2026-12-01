# P03 · Independent methods review · V1

2026-12-01 UTC. Reviewer /root/p01; no P03 implementation edits. Linux, CPython 3.12.14. Commands run from urn-coupling--c792--p03.

|Artifact|SHA-256|
|---|---|
|docs/protocol.md|29ea0b9ac809c88fa73983330fd219d51a4889ede020f768e102f1c4f689809c|
|urn_model.py|6cddb3aef0041da7f035f5c1eece78898cb6dcba1362622f2d8a4249d856ccb9|
|urn_study.py|e5cab3ad12bbd134574e08b0d33c5d4e80bb2c6347074267aa3acb49986a9a07|
|audit.py|f3084ea3bcf9749f9eb0d544f00ad686705c84b00668ea7e2a6c771dd34fe6a3|
|evidence/registered/summary.json|736e6ab388b9ea1045ec297455401717db6b5160db52c8902082a83d61a98f29|
|test_urn.py|205630ee7dac81dfcca1b60263ac019d9886ed8641ba9955b8390b82a055d974|

## Independent execution

`python -B -m unittest -q` ran 10 tests successfully. Ran `python -B urn.py run --out <fresh-temp-dir>` and byte-compared blocks.csv.gz, manifest.json and summary.json with the distributed evidence. All three matched. `python -B audit.py evidence/registered` checked 10,240 blocks. Four methods share tickets at the block level; paired errors use squared deviations from the same exact target. The maximal construction puts min(pᵢ,qᵢ) on the diagonal and couples the disjoint residuals independently. Expected payoff difference derives entirely from the given marginals.

I independently expanded both payoff distributions on their smallest common integer grid, sorted both expanded lists and paired equal ranks. Applying the rearrangement inequality then computing the variance exactly checked the payoff-CDF minima, including ties and zero-mass categories, without using the implementation’s quantile walk. In fixture order the independent optima were 96/625, 6/25, 0, 0, 0, exactly matching the saved values. These five cases are designed demonstrations; they support the stated mathematical findings, with no claim to estimate prevalence in a population of applications.

## Findings and follow-up

**P03-M1 · The audit can certify an impossible recorded draw.** On a temporary copy, take the first flat/maximal block. Its true joint is [[1/4,0,0],[1/4,1/4,0],[0,0,1/4]]. Move one observation from row-major index 3 (positive probability) to index 1 (zero probability), leave the rest of the row alone, recompress and refresh the manifest’s raw-file checksum. This preserves every observed summary checked by audit.py, including the block mean and diagonal count. `python -B audit.py <modified-copy>` returned 0 and reported 10,240 verified blocks. The numeric file hash detects accidental byte changes; a regenerated manifest cannot detect an internally impossible observation by itself. Suggested owner /root/p03 action: independently check every positive raw count against a strictly positive probability for its stored method, and cover this example. V1 status: reproduced; correction awaits retest.

**P03-M2 · The published decision flags escape verification.** After copying the intact registered directory to a fresh temporary path, read summary.json, set `s["hypotheses"]["H2"] = False` and write the file back. `python -B audit.py <modified-copy>` still reported all blocks verified with exit 0. The saved theoretical values are sufficient to recover the decisions; the actual unmodified H2 holds. Suggested owner /root/p03 action: independently derive expected flags for registered inputs, compare key set and values, and distinguish custom experiments. V1 status: reproduced; correction awaits retest.

The two findings concern internal evidence checks. The unmodified archive and exact mathematical conclusions passed independent recomputation.

## V2/V3 independent retest · 2026-12-01

Revised SHA-256: audit.py `74ccaa7a80197581299ca79c591e76130eabf61182fbcea1093746ae57fdb8b0`, urn_frontier.py `b11760406017396089cd98ea06554132681b94994e43d1920a8db92d0a58e2ca`. Independent reviewer /root/p01 reran `python -B -m unittest -q` (21 tests passed) and `python -B audit.py --require-registered evidence/registered` (10,240 genuine blocks passed). I reapplied my two V1 mutations on isolated copies. A refreshed checksum and the impossible flat/maximal observation now caused exit 1, “zero-probability cell ('flat', 'maximal', 0)”. Flipping only H2 now caused exit 1, “hypotheses inconsistent with exact results”. **P03-M1 and P03-M2 closed.**

I independently enumerated all pairings of expanded integer marginal labels for middle-common and frontier-bends. For each permutation, I computed agreement and payoff variance as rational numbers. This yielded 2 and 48 distinct projected points respectively. For thresholds `t = max_agreement * i / 12`, i=0..12, I examined every feasible pure point and every two-point mixture straddling t. A fixed pair of marginals defines a transportation polytope; splitting weights into equiprobable marginal units represents its couplings by convex combinations of pairings. The resulting 26 exact optimum variances all matched `python -B urn.py frontier --input <fixture> --agreement <t> --json`. Supplemental method passed at the recorded version.
