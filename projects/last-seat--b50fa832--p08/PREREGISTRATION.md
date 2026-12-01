# Frozen analysis plan · 2026-12-01

Does transferring people between the last awarded and first excluded states always find the smallest positive integer transfer that changes a Huntington–Hill allocation?

Primary hypothesis: the minimum direct crossover among all distinct awarded-last / excluded-next pairs matches an independent exhaustive transfer oracle in every small case. A single disagreement rejects this empirical hypothesis. The stronger production solver checks every physical donor/recipient transfer for *any* crossing, including a crossing with an unchanged state. Its disagreement threshold is zero. Secondary hypothesis: the adjacent-pair shortcut sometimes overestimates or misses a finite radius. One witness suffices. If there is none, report the tested coverage. Count a boundary belonging to the same state as unavailable, and report such cases separately from failures on distinct boundaries.

## Models and metrics

Positive integer counts; one guaranteed seat per state; fixed total house size; rank squared priorities exactly, breaking ties in favor of the earlier input row. One transfer moves t positive whole people between distinct states and leaves the donor with at least one. The target is any change in the state seat vector. Separately measure the radius of a one-state addition for the official case. No real-world uncertainty model.

Report exact, direct and boundary radii; count finite overestimates, unavailable same-state boundaries, other misses, and exact matches by family; retain a constructive witness and the distribution of exact radii. Baseline is a direct priority crossover of the two boundary entries. Oracle: enumerate all amounts and all legal physical transfers, re-sort all candidate seat priorities with exact fractions, stop at first changed allocation. Use memoization for small shared tables.

## Matrix

- Every labeled triple from 2 through 18 inclusive at house sizes 4 through 9 (29,478 cases).
- Seeds 101–120, each state count 4–10, with equal (common level 2–18), near-equal (common level plus uniform integer -1 to 1), and skewed (one state 20–50, others 2–8) populations. For each family use its own deterministic seed, extra seats uniformly 1 through twice the number of states. Total 420 cases. Oracle comparison for all.
- Explicit cut ties, one-person donors, one-state and no-extra-seat cases, and priorities too close to separate in binary64.
- Official 2020 Census table, 50 states and 435 seats. Match all published state seat counts and available priority ledger ranks, save the witness, check each feasible directed transfer at min(t-1, donor capacity) and recompute the changed allocation. Official case excluded from the small exhaustive oracle.

No exploratory fixture will be added to the frozen matrix. Interpret synthetic failures as generator-specific frequencies. Report protocol changes and resource limits.
