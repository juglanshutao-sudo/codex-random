# V3 targeted refinement — declared before changing the initializer

Date: 2026-12-02. This is a second owner experiment, following the preserved 1.1.0 primary run. It does not replace the primary run or constitute independent review.

## Observed problem and hypothesis

The primary `examples/v3/output-original-384/plan.json` records six `counted_csp` initializers exhausting their 5,000,000-work budget. The subsequent swap fallback still finds valid layouts. The extra, independently witnessed full four-color 384 plate also exhausts this budget for initializer seeds 0, 1 and 2. These are distinct observations: the former has 144 biological groups and sparse occupancy; the latter has four groups and tightly coupled row/column caps.

First measure the current implementation with the same concrete initializer seeds and a profiler. The inspected propagation loop rebuilds every group's support set by visiting every unassigned cell and every group in its domain. Hypothesis R1: maintaining reversible per-group support bitsets avoids this repeated scanning and permits the original 384 input to finish within the default budget. Implement and measure this change alone before adding another propagation rule.

Hypothesis R2: sound residual row/column capacity bounds can reject dead branches earlier on tightly constrained multicolor inputs. For an entity with `remaining` copies, sum the maximum available capacity over disjoint rows (or columns). If this sum is below `remaining`, the branch is impossible. For one scope, at least `remaining - capacity_of_other_scopes` copies must go there; if that lower bound equals all supporting cells, those cells must take the entity. A biological entity's capacity is bounded by both its own cap and its parent treatment's remaining cap. Treatment support is the union of its biological groups. Empty cells are excluded from these entity bounds. This is a necessary bound, not an all-different or max-flow completeness claim.

## Controlled comparison and counter accounting

Preserve `evidence/v3/` and `examples/v3/output-*` unchanged. Store all new runs in `evidence/v3-refinement/`, `examples/v3-refinement/output-*` and `tmp/v3-refinement/`. Before editing production code, save a source checksum and an actual baseline profile and measurements. Repeat the same direct initializer cases after cache-only and after capacity propagation. Use the six seeds actually recorded in the original-384 primary plan, and the three extra four-color initializer seeds. Keep limits at 20,000 attempted alternatives and 5,000,000 work units.

Decision nodes keep their definition: attempted alternatives. Backtracks and prunes remain separately reported. Propagation work changes its implementation unit when support bitsets replace scans. The new result must identify `work_model`; count actual cell/group inspections, changed support bitset words, support popcount words and capacity checks as documented in code. This is a deterministic implementation budget, not machine instructions or elapsed time. **Work totals from different work models are not numerically comparable as algorithmic speedups.** Record wall time independently, with profiling times clearly distinguished from ordinary times. A single noisy observation does not establish a general performance advantage.

## Correctness gates and retained limitations

1. Re-run the identical 180 frozen small raw inputs, with the independent physical oracle enumerating assignments and both auto and forced-CSP modes. Any feasible input falsely declared infeasible rejects the change. Backtracking cases exercise restoration of cached support sets.
2. Run the complete declared CLI/reopen/replay/forgery matrix again in fresh paths, retain the earlier hashes and outcomes, and verify all final witnesses independently. Extend the source manifest's explicit technical-doc list to include this protocol.
3. Add a regression for the observed original-384 initializer budget failure; write and run it before the cache change. Avoid declaring the additional four-color stress an acceptance success in advance. If it remains unknown, retain that result with its independently valid witness.
4. Recheck zero/tiny budgets and retain the distinction between exhaustive proof and bounded unknown. A support/capacity bound may prove failure only because it is necessary for every feasible completion.
5. Document final initialization validity, final soft objective, timings and counters separately. Soft swaps may improve a witness, but cannot justify an invalid initial feasibility claim.

The final production version and solver identifier will change if deterministic seeded outputs change. The primary 1.1.0 bundles remain reopenable historical plans.
