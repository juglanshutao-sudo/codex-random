# P01 V3 independent problem and literature retest

Project `20261201-3b56c536-P01`. Reviewer `/root/research_literature`. Exact frozen version `715604ebd399dfabb9732cadd137c14b8f400fdf`.

**PASS.** The ranking and tie-handling claims hold across the released held-out profiles. No open blocking findings.

I independently rescored all 120 permutations for each of 480 simulated five-candidate profiles under each weighting rule. Pair-direction bit vectors and integer disagreement sums gave the same optimal counts, counts conditional on each first candidate, distance extrema, winning candidates, witness and top-choice credit as the new implementation and trial records. The simulator supplied input ballots; the exhaustive oracle had no dependence on the subset recurrence.

In the imbalanced shared-prototype cell 63 of 120 group-weighted profiles admit optimal orders with different distances from truth. The worst attainable mean group distance was 1.8583 and the best ballot distance 2.3417. Thus every tie resolution gives a smaller group-weighted average for these profiles. In the imbalanced independent cell the best group distance 1.50 exceeds the worst ballot distance 0.7833. These are secondary sample-level comparisons. They do not establish an advantage on every profile or in an arbitrary panel population, and the updated text correctly limits its claim. The registered top-choice estimand and predeclared seeds are preserved.

Prior implementations already enumerate optimal Kemeny rankings or support weighted data. The additional counts and extrema make the dependence experiment auditable; they warrant no new weighting optimality theorem. The preferential-voting fixture and the package capabilities remain accurately attributed. [Preferential Voting Tools](https://pref-voting.readthedocs.io/en/stable/other_methods.html) · [Corankco](https://corankco.readthedocs.io/en/latest/corankco.html) · [ConsRank](https://cran.r-project.org/web/packages/ConsRank/refman/ConsRank.html)

## Commands and raw evidence

The commands below ran on Linux x86_64, CPython 3.12.14. Both verification commands exited 0. The source consultation and earlier version-specific observations are in [the first-stage review](report.md). [Independent check source](retest-715604eb.py) · [Independent raw output](raw-715604eb.txt) · [Project verifier output](verify-715604eb.txt)

```sh
cd /workspace/20261201-3b56c536
mkdir -p /tmp/research_literature-715604eb
git archive 715604ebd399dfabb9732cadd137c14b8f400fdf projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/research_literature-715604eb
cd /tmp/research_literature-715604eb/projects/panel-rank-weighting--3b56c536--p01
python3 -B verify.py > /workspace/scratch/reviews/P01/research_literature/verify-715604eb.txt 2>&1
python3 -B /workspace/scratch/reviews/P01/research_literature/retest-715604eb.py > /workspace/scratch/reviews/P01/research_literature/raw-715604eb.txt 2>&1
```
