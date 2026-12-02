# V3 evaluation protocol — frozen before implementation

Date 2026-12-02. This is owner evaluation, not an independent review. Original V1 logs and outputs must not be overwritten. New artifacts are written to `evidence/v3/`, outputs to `examples/v3/output-*` and transient comparisons to `tmp/v3/`.

## Hypotheses and rejection conditions

H1: structural initialization finds feasible fully occupied strict two-color 96/384 boards at seeds 0/1/2, with the same two candidates and 10,000 soft-swap budget per candidate as the preserved V1 challenge. Each input has an explicit independently checked parity witness; all six must be valid. Zero soft iterations must also retain a valid initialized witness.

H2: correctness extends beyond intact checkerboards: holes/reservations, controls, fixed samples, disconnected components, isolated wells, unequal group counts, more than two colors, biological group caps and combined row/column limits. Declared mathematical impossibility must agree with an independent brute-force oracle on small instances. Any oracle-feasible case reported `proven_infeasible` rejects the implementation.

H3: budget exhaustion is distinguishable from infeasibility. Force zero/tiny initializer and zero soft budgets on a known-feasible nontrivial case; `unknown`/CLI `search_exhausted` is required unless the budget-free necessary checks really prove infeasibility. Exhaustive search may certify infeasibility only after all alternatives or sound necessary bounds are eliminated.

H4: structured candidates retain or improve their initial soft objective, preserve exact fixed units and unit multiplicity, support deterministic replay and JSON/CSV/PDF/SVG reopening. A resealed forged initialization witness or provenance claim must be rejected by the independent verifier where it is an independently checkable claim.

## Declared matrix

1. Preserve the old V1 six failures. Run a current explicit random-initializer baseline and the default structured method on the same six inputs, seeds, candidate count and swap budget; report initializer work separately (additional budget is not free or equal computational effort). Do not claim a scientific timing superiority from a single run.
2. Fixed edge cases: a connected full 5×5 board with 13/12 groups and a compatible fixed unit; the opposite capacity incompatible case; two disconnected components whose orientations must balance counts; nonadjacent fixed positions imposing an inconsistent component orientation; controls/holes; a sparse plate with empty capacity; full three-/four-color cases; biological-only adjacency; treatment and biological row/column caps jointly. Include a 32×48 deterministic structural size test without generating hundreds of manifest pages.
3. Independent finite oracle: at least 100 deterministic small instances up to six eligible cells, with independent physical-neighbor and row/column checks, varying holes, counts, fixed units, treatment/biological adjacency and caps. Enumerate assignments directly without core/initializer/diagnose; retain raw per-case counts, feasibility and statuses. Compare a generously budgeted CSP to all oracle results; exact solver path must not bypass CSP in this evaluation.
4. Budget tests: zero and tiny node budgets plus the same input with sufficient budget; record unknown transitions separately. Early contradictions count as proofs only if their reason is reproducible from the input.
5. CLI: at least one full 96, one 384, one holed/controlled/fixed custom and one multicolor/caps case through plan→independent validate→export→byte comparison; one impossible case and one bounded-unknown case with saved failure reports; compare/manual selection; installed package outside source tree.
6. Visual/export: render every page of representative V3 PDFs, inspect contact sheets and key full-size pages, independently render SVG, parse all SVG and check every export hash. Old frozen V1 plans must remain valid and re-exportable; do not demand old render bytes after a documented renderer change.

Report counts and failed inputs exactly as observed. Freeze complete production source after evaluation; independent reviewers then bind to the root's exact immutable target. Additional cases added after observing failures must be labeled regressions, not silently treated as preregistered success.
