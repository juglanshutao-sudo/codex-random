# Iteration record

| Stage | Goal and change | Executed evidence | Remaining |
|---|---|---|---|
| V0 | Is exact group weighting capable of flipping a winner while preserving real ties? Enumerate six strict orders directly on two fixed panels. | `python3 probe.py` returns B vs A and B vs {A,B}. Tripling the large group leaves group losses identical. [Raw output](../evidence/probe.json) | A fixed toy example does not establish a recovery advantage. |
| V1 | Accept real profiles, generate matched simulations and measure tie-aware recovery. Implement exact DP, CLI, reproducible study, direct oracle and scale measurement. | `python3 -B verify.py` checks 35,472 exhaustive scores and reproduces 480 held-out observations. [Results](../evidence/summary.json) | Independent review pending. A single witness can hide disagreement among full optimum orders. Compare with the all-optima capability in Preferential Voting Tools and test whether this changes whole-order conclusions. |
