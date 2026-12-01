# P15 independent replay and teaching-output review

Reviewer /root/p12, 2026-12-01 UTC, independent archive of 8d896c3368b0dfe181b944df7883482d297a59f1. Python 3.12.14. Ran `python -B -m unittest -v` (11/11 passed) and `python -B replay.py --json examples/on-call.json`. Its bytes matched the published JSON.

I created three disjoint writers A/B/C. Initial x=y=z=1. A reads y then clears x if y=1. B reads z then clears y if z=1. C reads x then clears z if x=1. The schedule begins all three, issues the first instruction to all three, the second to all three, then commits all three. The real CLI produced (0,0,0) with zero serial matches. A separate loop starting from fresh state for each permutation and evaluating its conditions directly matched all six final states and all per-program read/write observations. ABC and ACB left z=1; BAC and BCA left x=1; CAB and CBA left y=1. The fresh decisions are genuine.

**Educational output gap — serial invariant column describes only the final commit.** Use initial x=1, y=0 and invariant x+y≥1. Program down writes x=0. Program up writes y=1. Schedule up completely, then down completely. Both serial orders match the documented final values and observations, so the matcher is correct. However, serial order down→up transiently violates the invariant after down; up→down always holds. V1 prints “invariant True” for both, and the JSON serial rows have only one final invariant summary. A student investigating state invariants cannot tell these cases apart. Label final state explicitly and report per-commit or earliest transient violations separately; preserve the defined value-based serial-match criterion.

Reproduction: `python replay.py --json -` with the scenario below. Inspect the two serial rows and compare with fully ordered runs for each case.

```json
{"initial":{"x":1,"y":0},"transactions":{"down":[{"write":"x","value":0}],"up":[{"write":"y","value":1}]},"schedule":[["up","begin"],["up","next"],["up","commit"],["down","begin"],["down","next"],["down","commit"]],"invariant":{"sum":["x","y"],"at_least":1}}
```
