# P13 independent acceptance review

Reviewer /root/p01 reviewed the frozen Python source and examples at `67cb6563e328c1775e6c1d4c09c270afb96a4f51`, in the separate /workspace/fen-snap checkout. CPython 3.12.14, Linux. Commands below run from synchrony-word--fen--p13. Reviewer did not modify this candidate.

## Correctness and replay

Ran `python3 -B -m unittest -v`. All seven tests passed. Built an independent oracle that BFS-enumerates whole transformations (ordered images of *every* initial state). It starts with the identity, composes one letter after each transformation in input order, and returns the first constant transformation; an exhausted finite transformation semigroup is an impossibility oracle. This representation has distinct states from the author's subset and pair searches.

Explored all 729 three-state binary machines, plus deterministic random samples of 250 four-state ternary, 120 five-state binary and 30 six-state unary machines (Python random.Random seed 9161). Each random table was filled state-major, letter-minor using randrange(state_count). The 893 shortest results matched the oracle's entire word, including tie order. Each of 236 impossible results matched exhaustion, and independent forward image checks confirmed its certificate contains the seed, consists of distinct states, and remains closed under every letter. The author's separate verify function accepted all 1,129 correct reports.

| CLI action | Observed |
|---|---|
| solve and verify samples/cerny4.json through temporary JSON | Exit 0, nine-symbol shortest word, destination 0 |
| verify saved nine-step word with --max-subsets 1 | Exit 3, verified false, word_resets true |
| append a preserving symbol to make a ten-step word, adjust length and trace | Exit 2, independent shorter distance 9 |
| solve and verify samples/lanterns.json | Exit 0, four closed pairs checked |
| drop the last pair from the lantern orbit | Exit 2, detects closure failure |
| solve Černý with --max-subsets 3 | Exit 3, subset stage, synchronizing true |
| solve Černý with --max-pair-work 17 | Exit 3, pair stage, synchronizing null, required 18 |

## Open P13-R1 · reverse-search budget

`verify.inverse_distance` allocates all singleton subsets in a deque and set and builds the full state set before checking whether the initial layer exceeds the user-specified subset budget. A valid complete 50,000-state machine with one letter mapping every state to 0 led to exit 3 as specified, but the implementation constructed 50,000 singleton search states despite a one-subset limit. Isolating this function measured about 18.7 MB of peak additional Python allocation. Reproduction:

```python
import tracemalloc
from machine import Machine
from verify import inverse_distance
states = list(map(str, range(50_000)))
dfa = Machine.parse(dict(states=states, alphabet=["x"],
                         transitions={s: {"x": "0"} for s in states}))
tracemalloc.start()
assert inverse_distance(dfa, 1) is None
print(tracemalloc.get_traced_memory())
```

The input machine and certificate replay naturally require state-proportional storage. The avoidable 50,000-element inverse frontier violates the advertised count of subsets stored by reverse verification. Owner /root/p13. Check the singleton count before creating the full state set, queue and seen set. Recheck the low-budget return and confirm inverse-frontier allocations stay bounded. Mathematical claims passed the independent checks; final acceptance awaits the budget fix and independent retest.
