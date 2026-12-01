# P03 | Can one-label swaps rescue crowded maps?

## Question and preregistration

A map viewport has more point labels than readily fit. How often can a deterministic, budgeted exchange repair the omissions made by first-fit? How much extra work does that cost, and can a stronger greedy policy recover the same coverage?

Prespecified primary prediction: in 40 paired twelve-feature maps (20 corridor, 20 cluster), the exchange will recover at least 50% of the aggregate first-fit deficit against an exact oracle. Recovery = sum(L−G)/sum(O−G), G = first-fit, L = first-fit plus swaps, O = exact optimum. Denominator zero is inconclusive (no repair opportunity); recovery below 0.50 falsifies the prediction. Record per-family values, equal/strictly improved counts, gap quantiles, worst map, and all ties. Sparse control excluded from primary estimate: zero deficit possible. Timings have no pass threshold; report median paired solve-time ratio and separate graph construction time. No extrapolation from these synthetic distributions to real cartography.

## Input contract and populations

An instance is integer viewport W,H plus ordered features with unique id, integer x,y, label width/height and allowed corner mask (default NE, NW, SE, SW in this order, y growing upward). Each available candidate attaches by that corner, must fit in viewport inclusively, and must avoid strictly covering another anchor; positive-area intersection is forbidden, edge/corner touching is allowed. At most one candidate per feature, even if two candidates merely touch. Output chosen feature/corner pairs, coverage, candidate/edge counts, greedy insertions, swaps, candidate-pair probes, exact nodes, status and measured solve times. Validate all positions directly from raw input, bypassing the conflict graph.

Use Python standard-library random.Random(seed), successive unbiased integer draws, seeds 0 through 19 independently per family. For each feature, sample a coordinate pair until unique, then draw width uniformly in [5,11] and set height 4. Control viewport 120×80 with x in [2,118], y in [2,78]. Corridor viewport 48×24 with x in [2,46], y in [9,15]. Cluster viewport 48×30 with two centers (16,15) and (32,15); choose one center uniformly on each draw, then independent integer dx in [-5,5], dy in [-4,4]. Create 12 points per case. Keep the original order, no label weights. Fully serialize ordered input lists and report corpus SHA-256, making reproduction independent of Python PRNG evolution. Empty, singleton, edge-touching and no-valid-candidate corner cases are separate sanity checks.

Challenge 1, oracle independence and scoring. Independent per-feature depth-first branch-and-bound chooses each legal corner or skip. Upper bound = count already selected + number of remaining features that still have an available corner; never mark a truncated tree optimal. Tiny instances checked with a separate exhaustive Cartesian product of corner-or-skip assignments and direct geometry; verify all reported selections by direct geometry as well. Include the tractable (12 points) cohort separately from optional larger timing workloads.

Challenge 2, order dependence and deceptive local optima. Two witnesses have height 1, same y=0, NE only, point/interval starts at the intervals below. A width-appropriate viewport includes all. First-fit order is shown, with touching retained.
- [2,6), [0,3), [5,8): G/L/O = 1/2/2. Removing the center frees both leaves simultaneously.
- [1,3), [5,7), [0,2), [2,6), [6,8): G/L/O = 2/2/3. Each single removal opens only one available label; the three labels require a two-removal.
Include deterministic residual-minimum-degree greedy (ties on candidate id) as an additional control. It is stronger on these simple path witnesses and tests whether gains over first-fit are just order artifacts. A secondary reversal of point order, with stable feature identifiers and no relabeling, quantifies sensitivity; do not mix reversal rows into primary outcomes.

## Competing algorithms and measurement

First-fit visits features in input order, selecting the first legal corner. Its output is maximal. Local search starts at that set; for each selected candidate in ascending stable id, collect off-solution candidates whose only selected neighbor is that candidate, find a pair without an edge in ascending stable id order, replace, greedily refill, and restart. Stop after eight accepted exchanges or local optimality; a swap increases the label count monotonically. Distinguish budget hit and neighborhood exhaustion in outputs. Residual-degree control repeatedly chooses the lowest active degree, selects that vertex and removes its closed neighborhood. Exact branch-and-bound objective is maximum feature count. Equal optima may have different corners. Time deterministic solvers over five in-process warm runs, reporting actual median wall-clock and host/runtime; time graph building separately, record deterministic workload counts as supplemental measures.

A compact case atlas can render each witness and one densely seeded case under each method with exact coordinates. Every arranged outcome can be inspected alongside machine-readable data. References motivate the problem/method, without implying our compact implementation reproduces the authors' time bounds or experiments.

## Literature read

- Wagner, Wolff, Kapoor & Strijk (2001), Three Rules Suffice for Good Label Placement, pp. 1–4, 14–15. Defines label-number maximization and the four touching-corner positions, and decouples geometric construction from graph optimization. Their elimination rules are a different algorithm. https://www1.pub.informatik.uni-wuerzburg.de/pub/wolff/pub/wwks-3rsgl-01.pdf
- Andrade, Resende & Werneck (2008), Fast Local Search for the Maximum Independent Set Problem, §§2–3. An improving one-to-two exchange takes two mutually nonadjacent outside vertices that each have exactly the same unique blocker. Their algorithm implements this in linear time. The proposed compact solver only borrows the neighborhood. https://mauricio.resende.info/doc/ls-indepset.pdf
- Christensen, Marks & Shieber (1995), An Empirical Study of Algorithms for Point-Feature Label Placement, §§2–4. Uses a four-position setting in part, compares varied densities and documents local minima, with objectives in some experiments counting obstructed labels. These differences preclude comparing their reported scores numerically to ours. https://www.eecs.harvard.edu/shieber/Biblio/Papers/tog-final.pdf
- Haunert & Wolff (2017), Beyond Maximum Independent Set, §1. Distinguishes basic cardinality/conflict criteria from richer ambiguity and clutter measures, and explicitly proposes exact solutions as tests for heuristic quality. This bounds the claim to coverage. https://www.mdpi.com/2220-9964/6/11/342

## A different direction

If a label-placement project collides, an independent candidate would examine streaming quantile summaries, estimating fixed quantiles with a deterministic Greenwald–Khanna summary versus a fixed-size reservoir, under sorted, reverse, periodic, skewed and uniformly permuted integer streams. Evaluate actual rank-error interval for ties against an exact sorted oracle and sample memory/work. This is a new topic requiring its own prior-art and uniqueness review.
