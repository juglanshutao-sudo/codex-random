# Seven finite-rack proof comparisons

The independent reviewer supplied a 20-board case and a greedy counterexample. Five additional orders exercise short last cuts, same usable capacity with different raw length, asymmetric trim and part mixtures. Each revision receives the same physical boards, demands and 100,000-unit allowance. Each work unit is a board-state or pattern-prefix visit. The table measures search visits. V3 also builds bounded dynamic-programming tables before search, so a one-visit proof still costs preparation.

| Job | V1 visits | V2 visits | V3 visits | V3 result (drawn ticks, boards) |
|---|---:|---:|---:|---|
| 20 identical sticks, ten 48 mm parts | 100,000, feasible | 41 | 1 | optimal (1,000, 10) |
| 6, 5, 3, 2, 2, 2 on three tens | 141 | 107 | 65 | optimal (20, 2) |
| Window frame | 76 | 76 | 71 | optimal (3,593, 3) |
| 100 usable, 100 or 104 raw | 100,000, feasible | 225 | 1 | optimal (1,008, 10) |
| Mixed sizes with exact fills | 65,029 | 5,561 | 2,657 | optimal (626, 6) |
| Thirteen 48s, only 12 possible slots | 1,505 | 53 | 1 | infeasible |
| Mixed capacities, twelve 50s | 1,257 | 140 | 37 | optimal (632, 6) |

V1 results were cross-checked through the frozen CLI at `14ae3f8`. The release retains historical search behavior so that old certificates and the comparisons can be reproduced offline. Run `python studies/benchmarks.py 1`, then repeat with `2` and `3`. All seven fixtures are defined in that script. [V1 results](../evidence/v1/work.json) · [V2 results](../evidence/v2/work.json) · [V3 results](../evidence/v3/work.json)

## Permuting physical boards

Two boards may exchange assignments only when their **raw lengths and usable lengths** match. Equivalent boards are contiguous in search order. If a plan skips the first and draws a later equivalent stick, swap their patterns and remeasure from the new stick's left trim. The objective and the usable space are identical. So once an equivalent stick is skipped, the entire remaining group can be skipped. Distinct raw lengths remain distinct even at equal usable capacity. Coordinates and trim accounting always refer to the physical ID actually drawn.

## Using finite capacity to prove a lower bound

The MO-book cutting-stock chapter prices patterns with a knapsack subproblem on possible parts within a stock length. For our small finite rack, we use a different 0/1 knapsack relaxation. For each exact finished length and each suffix of the rack, compute the cheapest collection of distinct boards with enough slots for that length. This reverse viewpoint retains the finite supply and actual raw length of each board. [MO-book worked formulation](https://mobook.github.io/MO-book/notebooks/05/06-cutting-stock.html)

For a board of usable length U, part length L and kerf K, start with floor((U+K)/(L+K)) copies. If the positive final gap is smaller than K, remove one copy. This gives the exact homogeneous slot count for a full-width blade. Removing a piece of another length from any feasible multi-piece pattern frees at least that piece plus an intervening kerf, so every length class in a mixed pattern fits within its homogeneous slot count. The calculation uses **exact sizes**. For example, a 48 and a 49 fit a clean 100 with kerf 3 even though two 48s would leave an illegal 1 mm edge.

At each board the table compares skipping it with taking it once and satisfying the remaining slot count from later boards. It retains the smaller raw-length/board-count pair in lexicographic order. Insufficient total slots rule out the branch. For different required sizes we take the maximum lower bound because their boards can overlap. At the reviewer’s equal-stock root the bound is 1,000 ticks on ten sticks and equals the greedy certificate. Twenty sticks × ten requested pieces entails 200 positive-demand table cells before this single search visit. In general the positive-demand table cell count is at most boards × total pieces (12,800 under current limits). This is a relaxation; the mixed-size case still requires 2,657 visits.

The seed-61073 oracle checks all labeled assignments on 220 small jobs. An additional 400 seed-39127 jobs emphasize reused board profiles, mixed trim ends, kerf and repeated sizes. The labeled oracle uses an aggregate final-gap criterion and no search bounds. A separate small enumeration also checks the homogeneous slot bound against mixed-size feasible patterns. No cases disagreed. Rerun with `python -m unittest -v test_stock`. These finite checks give coverage of tiny orders; they are not a benchmark for a commercial shop.
