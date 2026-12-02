# V3 design — bounded constructive feasibility before soft optimization

Protocol written before V3 production changes. Project P07, same owner `/root/p07`, 2026-12-02. V1 source/evidence and its six failed checkerboard searches remain historical files. New results belong under `evidence/v3/` and `examples/v3/`; no old result is overwritten to imply it had passed.

## V2 corrections carried into this stage

P07-OPS-001: the old schema-1 source manifest is an immutable V1 record. Leave `evidence/source-manifest.json` untouched. A schema-2 current production manifest will use an explicit stable inclusion policy and a new default filename `source-manifest-current.json`. Include package/test/script source, input fixtures, dependency/license files, README and named technical designs/protocols; exclude reviews, owner reports, iterations, visual review reports, project status metadata, evidence and generated outputs. Review reports can then cite the production digest without a cycle. This local source-only digest is distinct from the root's canonical project-delivery digest.

P07-OPS-002: set `project.json.category` to exactly `C`. Status/report changes do not alter the new production digest.

## Problem and falsifiable goal

V1 shuffles units then tries local swaps. A fully occupied eligible graph with a strict two-group adjacency rule has only a small number of colorings, separated by many hard-violating swaps. Feasible 96/384 checkerboards were missed in all six declared runs. V3 must supply a feasible initial assignment by using constraint structure, without enumerating permutations of interchangeable technical units or hard-coding a plate size/pattern.

Goal: solve those six known-feasible boards before soft search, plus nontrivial disconnected/holed graphs, fixed units, unequal treatment counts, multiple colors and biological/row/column constraints. A partial search must return `unknown` or preserve CLI `search_exhausted`, never claim infeasibility. Exhaustive component orientation or complete CSP search may report infeasibility with a traceable proof type. Every supplied layout remains independently checked before freezing.

## Architecture and planned algorithm

1. Retain V1's exact objective and <=8-well exhaustive optimizer. Preserve explicit `--initializer random` as an honest legacy baseline; the default hybrid initializer has a separate deterministic node budget.
2. Build the eligible-well adjacency graph from actual unavailable/edge/control cells. If the graph is fully occupied and a hard adjacency rule has exactly two effective groups, BFS two-colors each connected component. A component has two possible orientations. Fixed units restrict orientations; component color counts and row/column capacities are considered jointly. Enumerate orientations with deterministic pruning/budget. This is a graph theorem for any eligible graph, not a rectangle lookup. Biological details not represented by the coarse grouping must still be assigned by the general search; a coarse coloring alone cannot prove full feasibility.
3. General finite-domain CSP assigns group labels to wells, treating an empty eligible well as another counted value without adjacency conflicts. Grouping is fine enough to preserve every hard constraint (biological grouping when needed; treatment grouping otherwise). Use fixed assignments, exact remaining group counts, forward constraints, row/column cap counters, adjacency exclusions, capacity bounds, a most-constrained variable ordering and deterministic seeded tie-breaking. Assign interchangeable concrete units only after group feasibility, with fixed unit identities preserved.
4. Bound actual search work deterministically, and record nodes, backtracks/prunes, method, status, reason and budget. Iterative search or a safe explicit size guard avoids Python recursion failures at the supported 1536-well maximum. Unknown does not imply no solution. Any incomplete/guard-limited subroutine must propagate unknown.
5. Feasible initialization supplies a retained incumbent to the existing soft row/column/adjacency optimizer. The initializer's cost must not be lost if local swaps make no improvement. Keep legacy candidate seeds and separate initializer randomness so random-baseline runs remain comparable. Frozen plans record initializer settings/provenance and initial feasible witness. Independent verifier checks the initial witness and all final candidates rather than trusting solver-reported status or soft scores.

## Risks to resolve explicitly

- Two-color component orientations must respect counts and fixed positions, including isolated wells and disconnected components. A locally valid coloring with wrong global counts is not a solution.
- Biological identity is still `(treatment, biological_replicate)`; no semantic change or claim of independent subjects.
- Group compression must never merge values with different hard constraints; concrete IDs with fixed wells must remain distinguishable where needed.
- Row/column cap propagation can only prune on a sound upper bound. Soft balance cannot become an unintended hard constraint.
- A coarse coloring failure is a proof only when its constraints are necessary for the full problem; a coarse coloring success followed by bounded finer assignment is not a global proof of infeasibility.
- Finite node counts are reproducible but are not a wall-clock guarantee. Report remaining scalability limits; bound expensive propagation work as well as branching when necessary.
- Solver changes require new solver/version provenance. Old frozen plans must still validate/export without rerunning the new initializer.
- PDF/SVG must show actual initialization and feasibility audit without obscuring candidate tables; old frozen plans should render with their recorded software version.

Detailed frozen evaluation matrix: `docs/v3-validation-protocol.md`. References and exact read scopes will be appended to `docs/references.md` after actual primary-source access.
