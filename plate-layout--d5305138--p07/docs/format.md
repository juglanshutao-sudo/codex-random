# Frozen-plan and search contract — 1.1.1

This document specifies the current production behavior. Earlier design/protocol documents and 1.0.1/1.1.0 result bundles remain historical records. Specification and frozen-document schema remain 1; additive initialization records have their own schema 1. The production solver identifier is `structured-swaps-3`; explicit random initialization retains `annealed-swaps-1`, and small exhaustive search retains `exact-enumeration-1`.

## Hard constraints, identities and graph

Eligible vertices are precisely sample-allowed physical wells after edge exclusion, reservations and fixed controls. Edges connect orthogonally adjacent physical cells only when both are eligible. Removing a cell can split a component; the implementation never connects across a hole. Each technical unit occurs exactly once, fixed units keep both their well and original sample/technical-replicate identity, and any unused capacity is a counted empty value. Controls do not participate in sample constraints or allocation loss.

Treatment is the effective variable value unless biological adjacency or biological row/column limits require finer grouping. In that case each value is a `(treatment, biological_replicate)` pair. Distinct input records may share that pair, while identical biological labels under different treatments remain distinct. Concrete interchangeable units are assigned to the solved group slots afterward, preserving every fixed unit.

The full-occupancy two-group shortcut applies only when both groups conflict with themselves and not with each other. It reads the actual connected graph, including isolates and components interrupted by controls or reservations. Every proper coloring of one connected bipartite component is one of its two flips. Fixed groups and within-component row/column caps filter those flips; a subset-sum suffix and bounded iterative search reconcile exact group counts and coupled caps across components. It is not a fixed `(row+column)%2` layout generator. The independent parity witness used in evaluation is deliberately separate from this implementation.

All other constrained cases use a counted finite-domain CSP. Forward propagation removes adjacent conflicts, exhausted group values and saturated row/column values. A domain containing several biological values of only one treatment also propagates the unavoidable treatment conflict. Cardinality propagation forces a group when all its remaining supporting cells are needed. MRV, physical degree and seeded order choose the next cell; value ordering uses remaining demand/support, neighbor impact and current soft balance as preferences only. Search uses an explicit stack, not Python recursion.

## Reversible supports and necessary capacity bounds

`support_masks[g]` contains exactly unassigned cells whose domain permits group `g`. Domain removal, assignment, cardinality and capacity counters all share one chronological undo trail. Returning to a decision restores every mask and counter before trying the next alternative. The finite oracle checks both feasible and infeasible outcomes after backtracking; it does not inspect these implementation structures.

For a treatment, its support is the union of its biological-value supports and its remaining demand is the sum of their remaining counts. For a biological group, use its own support and demand. For each disjoint row or column, an upper bound is the minimum of supporting cell count, remaining demand, remaining entity cap and (for biological groups) remaining parent-treatment cap where applicable. If the sum of upper bounds is below remaining demand, no completion exists. Otherwise a scope must receive at least `remaining demand - sum(other scope upper bounds)`. If that lower bound equals all of its supporting cells, those cells must take this entity.

These are necessary bounds; they may miss conflicts. They never impose the soft capacity-proportional targets as hard equalities. Empty values are excluded. Demand at most one needs no additional scope bound after saturation propagation. A scan can stop once its partial capacity reaches twice the demand: every individual scope bound is at most the demand, so every possible lower bound is nonpositive and a capacity contradiction is impossible. This early stop weakens no deduction that this particular rule could make.

## Outcomes and budgets

| Internal initialization outcome | Evidence | Final solve behavior |
|---|---|---|
| `feasible` / `concrete_witness` | Complete concrete layout, checked against all hard constraints | Starts soft swaps from this witness; retains the best feasible incumbent, including the initial witness. |
| `infeasible` / `complete_proof` | Exact component/cardinality exhaustion or sound domain/capacity contradiction | Returns `proven_infeasible`; does not export a usable layout. |
| `unknown` / `decision_node_limit` or `propagation_work_limit` | A configured budget ended before a witness or complete proof | Uses the seeded random start and ordinary swaps; may still succeed. If no candidate becomes valid, final status is `search_exhausted`. |
| `not_requested` | User chose `--initializer random` | Runs the retained V1 random-initializer baseline. |

Defaults are 20,000 attempted decision alternatives and 5,000,000 implementation work units **per candidate**, in addition to soft swaps. `--initializer csp` bypasses the two-group component shortcut. With no active hard rule the initializer can shuffle without search work. The existing necessary checks and ≤8-eligible-well exhaustive solver precede heuristic initialization. Zero budgets disable constructive constrained search but do not turn an unknown into a proof.

Each candidate freezes initial layout, initial objective, initial hard-violation count, initialization report, final feasible layout/metrics, swap trace and derived seed. The final plan has `initialization_schema_version: 1`. Solver and software versions are recorded separately. Initializer RNG uses the first 64 SHA-256 bits of `plate-ledger-initializer-2:<candidate_seed>`; the existing candidate seed uses `plate-ledger-v1:<seed>:<candidate_id>`. Neither seeded optimization nor its candidate pool is uniform sampling from feasible layouts.

### Work accounting

| Counter | Definition and limits |
|---|---|
| `nodes` | Number of attempted decision alternatives; same definition in 1.1.0 and 1.1.1. |
| `backtracks` | Completed decision frames or component levels left after trying their alternatives. |
| `prunes` | Alternatives eliminated by contradiction or count/cap bounds. |
| `work` | Sum of the recorded implementation work categories; never exceeds `work_limit`. The next atomic operation may not fit, so exhaustion can leave a small unused remainder. |
| `graph_domain_cap` | Graph visits/edge checks, queued-cell processing, scope/cell inspections, value-order inspections and approximate DP-word accounting in the component routine. |
| `support_update_words` | Changed support masks, charged `ceil(eligible_cells/64)` per update. |
| `support_popcount_words` | Support-mask cardinality checks, charged the same approximate word count. |
| `capacity_union_words` | Biological support unions used for treatment capacity bounds. |
| `capacity_popcount_words` | Scope-mask intersections and cardinality checks used by capacity bounds. |
| `capacity_checks` | Residual-capacity and forcing checks. |
| `capacity_contradictions`, `capacity_forced_domains` | Separate event counts, not added again to `work`; useful for showing that the new rule actually ran. |

1.1.0 has no explicit work-model field and is interpreted as `domain-scan-v1`, which repeatedly counted every unassigned-cell/group-domain inspection. 1.1.1 records `support-bitsets-v2`; explicit random baseline records `not_requested` with zero work. These units are not CPU instructions, and Python big-integer operations are only approximated by 64-bit words. Work totals across different models **cannot be divided to claim speedup**. Wall times are recorded separately in evidence, not in deterministic frozen plans. Profiled and unprofiled times are kept separate.

## Independent verification and reopen boundaries

`plate_layout/verify.py` imports no solver, model, normalizer or objective function. It rebuilds every unit and physical well from the frozen specification, recalculates both capacity-proportional allocation losses and observed-margin contingency statistics, checks all fixed positions/hard constraints and compares every CSV field. It independently checks initial witnesses and hard counts, validates recorded work totals against their breakdown and limits, and checks that a feasible initial incumbent was retained or improved. It does **not** replay the search trace, prove that recorded counters are an authentic execution, authenticate software provenance, or certify random sampling. The hash is an integrity checksum, not a signature.

Export reads the frozen plan without solving again. Same-version reopening is tested byte-for-byte, including deterministic ReportLab output. Historical 1.0.1 and 1.1.0 plans are still semantically readable and independently validated, but their newly exported audit text or candidate CSV can differ after a renderer/format improvement. The footer uses the plan's recorded software version. Preserve the original bundle when original export bytes matter.

The stable current source manifest has its own schema 2 and explicit source scope. It includes production code, tests, scripts, input fixtures and named technical documents, but excludes review reports, owner/iteration/visual status documents, project metadata, generated evidence and output bundles. Historical `evidence/source-manifest.json` retains its original schema-1 scope and bytes. The root's eventual immutable Git snapshot binds the complete delivery; it is a different identifier from the source-only digest and each plan digest.
