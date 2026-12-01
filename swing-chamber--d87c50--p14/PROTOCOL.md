# Experiment recorded before the first run

Can a district holding a positive seat share lose all power when the quota changes? Test the concrete chamber [4,4,1] at every integer quota from 1 through 9. The one-seat district should have zero swings at quota 6. A positive swing there would refute that prediction. Equal-weight chambers are a counterexample to any claim that seats and power must diverge. Unanimity gives every positive-weight member equal power. A second example [2,1,1] at quota 3 should distinguish the two indices.

Compare the dynamic program's outputs to an independent oracle. Enumerate every winning subset, remove each member and count losses. Separately enumerate all permutations and record the first member to cross the quota. Compare the raw integers and validate each witness using the input weights. Test every sorted triple with weights 0 through 4 at every feasible quota, and additionally use seeded 4–7 member games. Failure means any mismatch. Repeated weights are distinct named players. Unreachable and zero quotas are outside the model.

Measure one descriptive census over every unordered five-member weight multiset in {1,2,3,4}, each legal integer quota once. Count games and games with at least one positive-weight dummy. These are equally counted representations, including rules that are equivalent. The result describes only this finite grid.

Time the DP on 8, 16, 24 and 32 members with rotating weights 1..7 and a strict-majority quota. Compare small games with the direct enumeration above. Sweep every quota for weights 1..12 and record runtime for later comparison, repeating three times and using the median. Timings are machine-specific. Weight range, member count and quota are separate drivers of cost.
