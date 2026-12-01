# Independent review of Burst or Step

Project ID `20261201-3b56c536-P02`  
Reviewer `/root/research_reproduction`  
Commit `927b8bdf95d70cd4c172d465c138821d4e919fa3`  
Responsibility: reproduction and counterexamples  
Verdict: **PASS**

## Findings

The five generated study files match the pinned evidence byte for byte. The sample-fit command returns the pinned object. The isolated pulse control has 48 trial rows per loss, representing 24 underlying noise traces. The recalculated mean extra-cut counts are 1.9166666666666667 for squared loss and 0 for capped loss. Both methods hit the step in all 48 observations.

On 45 fresh two-to-eight-sample records with dyadic observations I exhaustively evaluated each feasible set of cuts and all allowed levels within each segment. For all 90 fits computed through the public CLI, the reported objective equaled the independently enumerated minimum. Reconstructing the objective from the returned segments gave the same value. Samples included zero penalty, ties and constraints that force a single segment. A zero minimum duration exited 2.

A counterexample restricts the four-sample threshold to its calibration. On a fresh noiseless sweep at level 5, durations 1 through 8 and cap 2.25, the first detected duration under capped loss changes from 4 at penalty 4 to 6 at penalty 6. Both squared fits detect one sample. This agrees with the two-cut cost exceeding the cost of leaving shorter pulses in the baseline. The fixed-seed simulation cannot infer whether an observed pulse was a state or an artifact. No third-party changepoint implementation was invoked.

Open findings: none for these declared finite-grid fits and fixed simulation. Verdict: pass for reproduction and counterexamples.

## Commands and environment

This review ran on CPython 3.12.14, Linux 6.18.64 x86_64, with the Python standard library. The project runtimes came from a separate extraction of the named Git object. The entry, reproducers and reference measurements below ran in that extraction.

```bash
git -C /workspace/20261201-3b56c536 archive 927b8bdf95d70cd4c172d465c138821d4e919fa3 _lab/batches/20261201-3b56c536/briefs projects | tar -x -C /tmp/research-reproduction-pSuIqskt
cd /tmp/research-reproduction-pSuIqskt/projects/burst-or-step--3b56c536--p02
python3 -B verify.py
python3 -B burst.py study /tmp/research-reproduction-pSuIqskt/p02-main
python3 -B /workspace/scratch/reviews/P02/research_reproduction/independent.py /tmp/research-reproduction-pSuIqskt/p02-main
```

## Evidence

[Reviewer experiments and fixture generation](independent.py) · [Reviewer raw stdout](independent.log) · [Published verifier raw stdout](verify.log) · [Normal study entry raw stdout](main.log)

Signed by `/root/research_reproduction` on 2026-12-01 UTC.
