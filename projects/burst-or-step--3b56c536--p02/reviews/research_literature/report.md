# P02 independent problem and literature review

Project ID `20261201-3b56c536-P02`. Reviewer `/root/research_literature`. Frozen commit `927b8bdf95d70cd4c172d465c138821d4e919fa3`. Scope covers the V1 implementation, registered brief, results and comparison materials.

**Verdict. FAIL pending correction of misleading custom-run protocol metadata. The registered numerical result passes.**

## Question and prior work

Fearnhead and Rigaill’s penalized bounded-loss changepoint model already gives a minimum inferred segment length governed by penalty divided by the maximum per-observation loss. The project’s more specific noiseless interior-pulse comparison concerns two cuts and an exactly available pulse level: retaining the pulse saves d × cap and costs 2 × penalty. This mechanism and robustness principle have prior art. The practical contribution here is the finite calibrated-level implementation, paired noise study and label-equivalence control. [Fearnhead and Rigaill](https://doi.org/10.1080/01621459.2017.1385466)

The ruptures CostL1 fits medians by absolute deviations and offers a distinct segment cost. The changepoint manual specifies the last observation of a segment as the change index, and exposes penalty and minimum-length settings. These documents support the implementation comparisons in the README. Neither constitutes a measured comparator in these trials. [ruptures CostL1](https://centre-borelli.github.io/ruptures-docs/user-guide/costs/costl1/) · [changepoint cpt.mean](https://search.r-project.org/CRAN/refmans/changepoint/html/cpt.mean.html)

## Design and independent result

The earlier brief fixes the 0.10 loss margin and direction of the extra-cut comparison. Ancestor 8a1e052 contains the complete protocol including seeds, amplitudes, threshold and cap before study output. Pairing both fits and alternative event labels on the same noise is valid. The 48 isolated level/seed cases depend on 24 independent noise vectors, as the authors acknowledge. Capping removed 1.917 mean excess cuts and retained the persistent step in these cases. This provides no population noninferiority guarantee.

I exercised the public fit CLI on rectangular, noiseless pulses of lengths 1–5 between eight-sample baseline plateaus at three penalties, holding the cap at 2.25. The fitted pulse activated at duration 4 for penalties 3.375 and 4 and duration 5 for penalty 5. At the equality point d=3 and penalty=3.375, it chose the solution with fewer cuts. All 15 outcomes matched the analytic two-cut prediction. A physical interpretation of “artifact” versus “state” needs other measurements. The paired label exercise correctly demonstrates the identification problem.

## Required correction

Medium. The documented custom-sweep path writes contradictory descriptions of its event endpoint. I changed the default match_tolerance to 0 and seed_count to 2 and ran the public study CLI. The exported configuration says tolerance 0 and also says both endpoints are accepted “within one sample”. In study.py the event scorer checks distances against the numeric tolerance, so the text misstates what was counted. Similarly, the human-readable threshold and decision rule strings can be edited and exported even though the executable uses fixed constants. A recipient comparing protocols can attribute a difference to the wrong endpoint. Generate canonical rule descriptions from the actual resolved settings or reject contradictory inputs and describe fixed rules as such. Retest the saved protocol with tolerances 0 and 2 and verify that the descriptions identify the rule actually applied. The original registered tolerance was 1 and that run remains interpretable.

## Reproduction evidence

The review used a clean git archive from the author-independent review snapshot and CPython 3.12.14 (Clang 22.1.3), Linux x86_64. The steps below give the executed archive, project and independent-check commands. The last two commands each exited 0. [Full verifier output](verify.txt) · [Independent check source](independent.py) · [Raw independent observations](independent.txt)

```sh
cd /workspace/20261201-3b56c536
mkdir -p /tmp/research_literature-927b8b
git archive 927b8bdf95d70cd4c172d465c138821d4e919fa3 projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/research_literature-927b8b
git log --format='%h %s' 927b8bdf95d70cd4c172d465c138821d4e919fa3 -- projects/*p02 _lab/batches/20261201-3b56c536/briefs/P02.json
cd /tmp/research_literature-927b8b/projects/burst-or-step--3b56c536--p02
python3 -B verify.py > /workspace/scratch/reviews/P02/research_literature/verify.txt 2>&1
python3 -B /workspace/scratch/reviews/P02/research_literature/independent.py > /workspace/scratch/reviews/P02/research_literature/independent.txt
```
