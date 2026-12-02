# Iteration record

## V0 · Four-cycle sampling risk

**Goal.** Detect support loss or an obvious frequency bias from incorrect loop erasure before measuring stretch.

**Change.** Built an explicit, list-based chronological-erasure probe on a 2 × 2 square. Enumerated its four legal edge sets by deleting each possible cycle edge.

**Test.** `python3 -B probe.py` sampled seeds 0–4095. It erased 4,103 walk vertices and observed every legal tree. Counts were 1,021, 1,013, 1,078 and 984. Largest absolute difference from a quarter was 0.013184. [Preserved output](evidence/probe.json)

**Remaining.** A four-cycle frequency check cannot establish uniformity on all lattices or answer the route question.

## V1 · Route study

**Goal.** Test the specified local-tail prediction against shuffled-neighbor BFS and recover the actual routes behind extreme distances.

**Change.** Added the last-exit Wilson implementation, connected-grid CLI, fixed obstacle and terminal inputs, reproducible seed map, raw route and tree records, shortest-path controls, replicate quantiles, distance strata and plotted witnesses.

**Test.** The independent verifier reconstructed every recorded distance on 240 trees. Both grids gave median p95 19 for Wilson and 15 for BFS. The open-grid falsification criterion was met. Replicate 20 of the perforated Wilson condition contains a 47-hop detour for a one-hop edge. The annotated figure was rendered and visually inspected. [Verification output](evidence/verification-v1.txt)

**Remaining.** Independent review is pending. A substantive reference gap is the difference between optimizing average stretch (the paper’s criterion) and optimizing the edge-tail endpoint. Exhaustive small-grid comparison can test whether the two objectives select different trees.

## V2 · Scope of the negative result

Three independent reviewers reproduced the ordering on the original grids and inspected the theory. Their fresh 3×2 ladder identified a tie between the two family medians and unequal BFS support. Incorporated their explicit counterexample and distinguished the sampled root-preserving distribution from a uniform distribution on root-preserving trees. The archived 10×10 results remain the prespecified endpoint.

## V3 · Enumerate the competing objectives

Added an offline small-grid census with each edge mask and an exact mean, then compared all 2,415 4×3 trees. Two reconstructible masks reverse the ordering by mean and tail stretch. Independent Laplacian cofactors verified the total number of trees in three configurations, and a fresh CLI run reproduced the release census. The method intentionally rejects grids beyond the stated enumeration budget.
