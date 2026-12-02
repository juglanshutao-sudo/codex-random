# Plate Ledger — recovery design and frozen validation protocol

Project `20261202-d5305138-P07`, owner `/root/p07`, 2026-12-02. This restores the same project after the execution environment and unpushed files disappeared. Historical conversation records described 36 passing tests and five complete examples; those records are not current-run evidence. Every delivered execution log is regenerated in this environment. Recovery release: 1.0.1; V2 independent review and V3 implementation remain pending.

## Workflow and identity

Standalone Python CLI: JSON/sample CSV → necessary feasibility checks → seeded constrained candidates → diagnosis/selection → frozen portable JSON → CSV/SVG/PDF → independent reopening/verification. Support 96/384 plates and rectangles up to 32×48. Sample IDs are unique; display labels may repeat. Biological units are scoped by `(treatment, biological_replicate)`; technical units preserve their originating sample and replicate number. A blank control is not an unused well. CSV import is embedded into the normalized frozen specification.

Controls have fixed explicit coordinates and may occupy sample-excluded edges; reserved wells admit neither samples nor controls. Fixed sample units obey the same constraints as movable samples. Optional hard rules exclude orthogonal same-treatment or same-biological neighbors and cap each group's count per row/column. Unknown fields and ambiguous identities are rejected.

## Objective and diagnostics

For treatment g with n_g units and M sample-eligible wells, the expected row count is n_g times that row's eligible capacity divided by M. Allocation row loss is total squared deviation divided by technical-unit count N; column loss is analogous. The objective adds nonnegative configurable weights on those losses and on same-treatment/same-biological adjacent-edge counts divided by N. Empty plates have zero allocation cost, but no association information.

Separate treatment×row/column contingency tables use *observed sample margins* for Pearson chi-square and descriptive Cramér's V. A degenerate table reports null V, never a false zero. No post-optimization inferential p-values, independent-technical-replicate assumptions, or biological-bias elimination claims.

At ≤8 eligible wells, exhaustively enumerate distinct unit positions. Larger plates use seeded multi-start annealed swaps including empty wells. Capacity, cap, fixed-position and bipartite independent-set bounds can prove infeasibility. Bounded search failure is `search_exhausted`, not an infeasibility claim. Every exported incumbent must satisfy all hard constraints.

## Persistence and independent validation

Frozen records contain normalized input, complete unit identities, candidate layouts/seeds/metrics/traces, software/Python provenance and canonical SHA-256 digests. These are integrity checks, not signatures. The standard-library verifier imports no solver, normalizer or scoring code and independently reconstructs geometry, units, constraints, allocation losses, contingency statistics and all CSV fields. Output includes explicit row-major and column-major indices. Existing artifacts require `--force`; an export manifest permits deletion only of previously generated stale pages.

## Current V0/V1 matrix, frozen before rebuilding production code

V0: known 2×2 row-confounded layout V=1; checkerboard V=0; sparse single-occupied-row V=null; 2×3 independent exhaustive optimum=1/3. First run must actually fail before core reconstruction, then rerun after implementation. Retain both logs as new execution evidence.

V1: 96-well four-treatment CSV manifest with duplicate display labels, fixed sample, controls, edge exclusion and replicate caps; 384-well six-treatment manifest; asymmetric custom board with strict adjacency; empty preparation plate; Chinese identities. Test duplicate IDs, invalid/overcapacity/contradictory inputs, resealed forged scores/layouts, CSV tampering, seed determinism, byte-identical reopen/export, explicit manual candidate selection and stale-page cleanup. Rebuild all cases, parse SVG, hash all artifacts, render all PDF pages, inspect contact sheets and full maps, and test the installed package.

## Four visual directions and choice

1. Dark instrument console: dense status emphasis; unsuitable for printing.
2. Ruled laboratory notebook: tactile annotations; becomes crowded at 384 wells.
3. Editorial plate atlas: white paper, ink/teal, dominant well grid, direct treatment/unit codes, compact marginal key and provenance; selected.
4. Monochrome engineering drawing: strong coordinate discipline; dense hatch patterns would impair unit labels.

Landscape A4 output uses codes as well as color, explicit control/unused/reserved/edge states, enlarged 8×12 detail regions for dense boards, an audit sheet, and complete manifest pages. Latin fonts are embedded; Chinese text is rendered and extracted for verification. Renders are not browser screenshots.

## Sources and remaining horizon

The original pre-reset conversation actually read three official references in depth: SSI PlatePlanner QC and Study source/API; OSAT 3.24 vignette §§2–3 and container/export manual; Opentrons labware ordering/accessors. Their exact URLs, reading scope, attribution and gaps are retained in references.md. No package was copied or executed as a comparative benchmark.

Historical negative evidence identified dense strict two-color checkerboards as the V1 heuristic's weakness. Recreate a protocol and rerun it, without copying historical failures into new logs. V3 should address that mechanism with graph-aware construction or bounded MILP feasibility only after independent review coordination.
