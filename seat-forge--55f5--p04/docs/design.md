# Design and ownership

SeatForge is a research instrument for comparing school-seat allocation rules on fully specified synthetic markets. The owner of implementation, evidence and interpretation is the SeatForge P04 project agent. A separate reviewer handles review and retesting.

## Boundaries

A JSON market maps nonempty string student IDs to strict lists of acceptable school IDs, school IDs to nonnegative integer capacities, and school IDs to complete strict priority lists. Empty lists and zero-capacity schools are meaningful cases. Each school's first priority entry outranks all later entries. The input has no external data dependencies. All synthetic people and school IDs are invented.

Keep integer indices in hot matching loops and retain user IDs at the boundary. Parse once, precompute inverse priorities, then use the same priorities and capacities for every counterfactual. Boston groups unmatched students' proposals by round, closes seats irrevocably and sends rejected students to the next round. DA may process proposals in a queue. A rejection or displacement advances that student's cursor. Each proposal removes one edge from the remaining list of possible proposals. Distinct choice rules and data structures keep an accidental common implementation from masking their main difference.

The evaluator scores both outputs with original true rankings, enumerates distinct blocking edges, and includes exhausted lists in the unmatched count. The study runner emits per-market rows, deterministic aggregate summaries, exhaustive counts and a replayable witness. A user-facing command accepts a market file independently of the research generator. Invalid input produces a failure without a partial report.

## Validation layers

- V0 uses a hand-solvable oversubscribed two-school economy to test the interaction of irrevocability, displacement and truthful evaluation of a changed report.
- V1 exposes both mechanisms, market validation, the adjacent-swap diagnostic and a complete reproducible study. A standalone feasibility/stability enumerator cross-checks the small class.
- V2 fixes independent review findings and records separate retest evidence, including any explicitly retained limitations.
- V3 adds an analytic best-response frontier for Boston and measures the blind spots of adjacent swaps. The report-domain scope is fixed in the protocol.

Simpler alternatives were a prose-only comparison or a toy complete-list, single-seat simulation. Neither would exercise user-provided incomplete lists, distinguish a report from a student's underlying preferences, or test capacity and outside-option conventions. A full equilibrium solver would require assumptions on beliefs, information and simultaneous behavior beyond this unilateral question.
