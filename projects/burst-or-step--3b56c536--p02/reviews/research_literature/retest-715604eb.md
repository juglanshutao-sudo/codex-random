# P02 V3 independent problem and literature retest

Project `20261201-3b56c536-P02`. Reviewer `/root/research_literature`. Exact frozen version `715604ebd399dfabb9732cadd137c14b8f400fdf`.

**PASS.** The prior custom-protocol blocker is closed and the released sensitivity design and outcomes agree. No open blocking findings.

I submitted custom study protocols with tolerance 0 and 2 and deliberately contradictory rule descriptions. Both returned replacement descriptions matching the numeric tolerances and the executable rules. The published sensitivity protocol specifies 3 penalties, 3 caps, 2 amplitudes, 12 durations and 24 seeds. I constructed that Cartesian product independently and found exactly one raw observation for each of its 5,184 elements. I recalculated all 18 majority thresholds from the compressed rows and compared the two-cut noiseless predictions. Sixteen crossed within the tested durations. In the two cells with cap 1 and penalty 6 the predicted duration was 13 and the experiment ended at 12. I also fitted 48 trace settings using an independent quadratic partition search and matched all sampled event-hit flags.

The sensitivity study is an exploratory follow-up on the same 24 noise vectors, so 5,184 rows do not supply 5,184 independent traces. The fixed main comparison and its precommitted rule remain distinguishable from that follow-up. “At least half” includes exactly 12 of 24. Isolated pulses and genuine states can present identical observations. The pulse threshold needs long baseline plateaus and the assumed calibrated event level. Bounded-loss segmentation and its minimum-length mechanism are established; varying penalty and cap here gives a finite operating-characteristic study. The model and loss comparisons continue to be accurately situated. [Fearnhead and Rigaill](https://doi.org/10.1080/01621459.2017.1385466) · [ruptures CostL1](https://centre-borelli.github.io/ruptures-docs/user-guide/costs/costl1/) · [changepoint](https://search.r-project.org/CRAN/refmans/changepoint/html/cpt.mean.html)

## Commands and raw evidence

The commands below ran on Linux x86_64, CPython 3.12.14. Both verification commands exited 0. The source consultation and earlier version-specific observations are in [the first-stage review](report.md). [Independent check source](retest-715604eb.py) · [Independent raw output](raw-715604eb.txt) · [Project verifier output](verify-715604eb.txt)

```sh
cd /workspace/20261201-3b56c536
mkdir -p /tmp/research_literature-715604eb
git archive 715604ebd399dfabb9732cadd137c14b8f400fdf projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/research_literature-715604eb
cd /tmp/research_literature-715604eb/projects/burst-or-step--3b56c536--p02
python3 -B verify.py > /workspace/scratch/reviews/P02/research_literature/verify-715604eb.txt 2>&1
python3 -B /workspace/scratch/reviews/P02/research_literature/retest-715604eb.py > /workspace/scratch/reviews/P02/research_literature/raw-715604eb.txt 2>&1
```
