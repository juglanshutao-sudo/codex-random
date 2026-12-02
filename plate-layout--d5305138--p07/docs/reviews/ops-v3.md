# P07 independent final operations and visual review — V3

**Verdict: pass.** Both historical Minor findings are now independently closed. No new open defect was found within the bounded single-plate contract. The graph/CSP initialization, reversible support cache and residual-capacity propagation constitute real algorithmic additions; remaining hard cases and a worse soft-objective result remain explicit.

## Identity, source and historical evidence

Reviewer `/root/review_ops` is the original ordinary independent reviewer, with **no implementation participation**. Frozen local commit: `41def9adb283d26b043b7d760696a442818f4b72`. Complete project tree: `6bde3118e50c3bb7d5212d31d66156945f146d36`. The batch canonical helper binds **578 files** with SHA-256 `93d970503ac5dcdd9e2f4cbce61c5b2360c0ce524b6a15b121011adf96f33a4e`; each committed file's bytes were compared to the working copy. This full-delivery binding is distinct from the smaller author's stable source-only manifest. No final remote equivalence is claimed before it is independently checked.

The previous P07 V1 raw review artifacts were lost during an earlier environment incident. Historical information about the two findings is retained, but **this report does not recreate or impersonate those old raw executions**. Every final check below was run afresh against V3 1.1.1 / `structured-swaps-3`.

Read the project/common/review contracts, relevant user specification, current README/format/design/refinement protocol, and complete solver, initializer, parser, freeze/export, standalone verifier and renderer source. Initial visual judgments preceded any author aesthetic defense.

## Historical findings: actual trigger rechecks

| Stable ID | Severity | New status | Actual observation |
|---|---|---|---|
| P07-OPS-001 | Minor | **closed** | Current default `scripts/source_manifest.py --check` passes before and after adding a genuine reviewer Markdown file. In an isolated copy of all manifest-bound source, adding a new review and mutable `project.json` fields also leaves the manifest byte-for-byte unchanged and passes `--check`. The old schema-1 manifest's bytes remain unchanged. |
| P07-OPS-002 | Minor | **closed** | Actual `project.json.category` is exactly `C`. |

The new manifest names a stable scope and does not substitute itself for the root's canonical delivery digest. Adding later review evidence therefore no longer invalidates the project source check or creates a self-reference cycle. Trigger commands and output are in `commands.json`; `finding-rechecks.json` retains the stable IDs and observations.

## Independent correctness: concrete physical wells

The reviewer wrote `ops-v3-evidence/oracle.py`. Its truth calculation reconstructs rows, columns, actual excluded/reserved/control cells, concrete sample/technical identities and fixed wells directly. It enumerates injective unit placements, checks physical horizontal/vertical neighbors without bridging holes, checks treatment and `(treatment, biological_replicate)` caps, and recomputes capacity-proportional row/column losses using rational arithmetic. It does not call production validity, cost, graph or normalization helpers to decide truth.

**99 new inputs and 157,825 concrete assignments** yield **87 feasible** and **12 infeasible** cases. Automatic and forced-CSP initialization agree with exact truth in **198 runs**; returned witnesses satisfy every independently rebuilt hard constraint. The original exhaustive optimizer also matches the independently minimal soft objective on every small input. Cases include reserved holes, reference/blank controls, edge exclusion, fixed technical replicate 2, repeated display names, split sample records sharing one biological group, same biological labels under different treatments, empty samples, both axes' caps and alternative branches. Six failed decision alternatives and 26 capacity-forced domains occur in these runs; they are not all straight-line satisfiable tests.

A targeted regression additionally uses author fixture IDs 93/108/112 specifically to exercise completed backtracking. The inputs are identified as author fixtures, while truth is freshly recomputed by this reviewer's independent physical oracle. All **six auto/CSP runs** traverse at least one completed backtrack and correctly prove their independently enumerated impossibility. Three larger known-Latin-witness stress runs exercise thousands of backtracks while retaining honest budget exhaustion; their witnesses are checked independently.

## Why the stronger construction remains sound

The two-group shortcut applies only to a fully occupied actual eligible graph where each of two effective groups conflicts only with itself. Every proper two-coloring of each connected bipartite component is one of its two flips, including isolated cells. Filtering those flips by fixed group identities and within-component caps is necessary; exact cardinality and aggregate row/column caps are then enforced across components. This does not assume a complete rectangular checkerboard or connect across absent cells.

The general CSP uses treatment groups unless a biological rule requires the finer pair identity. Its counted empty value permits sparse boards without pretending an unused well is a sample. Concrete units are expanded only after group feasibility, with the exact fixed technical identities reserved. Domain removal, count changes, labels and support masks share an undo trail. A completed branch is accepted only after a concrete hard-constraint check.

Residual capacity bounds use sums over disjoint rows or columns. Each scope's count is bounded by its supporting cells, remaining demand and residual entity/parent-treatment caps. If the sum is too small, no completion can exist. If a scope must receive all of its supporting cells, restricting those domains is necessary. The early scan stop at twice the remaining demand is safe because no single scope's upper bound exceeds the demand; removing any one scope still leaves enough relaxed capacity, so neither this rule's contradiction nor a positive forced lower bound can occur. These are necessary conditions, not an assertion that local propagation solves every joint constraint.

## Complete installed CLI, editing and saved exports

An actual wheel/install was built from a review-owned source copy with `--no-index --no-deps --no-build-isolation`, using already installed ReportLab 4.4.9. Both module and console entry points run outside the production cwd from the installed copy. No dependency download or browser execution is claimed.

**63 installed module CLI invocations** are retained among **78 workflow commands**. They generate a template, edit its Chinese title/reserved/fixed technical-unit fields, explain and solve it, freeze and validate outputs, select another recorded candidate with an explicit reason/parent hash, compare different specifications, and export both CSV orders. **13 freshly generated bundles** undergo an additional independent reviewer hard/soft check for the selected layout, every feasible candidate and every initial witness.

Six representative bundles are reopened in new processes. **90 exported files**, including deterministic PDFs, SVGs, CSVs, JSON, manifests and audit records, match byte-for-byte. Fresh exports of historical V1 and 1.1.0 primary plans pass current semantic/CSV validation. The original 384 input is re-solved at its exact recorded seed, six candidates and 30,000 swaps each; its complete result matches the current frozen author result.

Existing-output refusal preserves every old file. A `--force` CSV-only export removes only the previously manifest-listed obsolete generated files and preserves a hand-written `notes.txt`. A fixed sample moved to a reserved hole and duplicate JSON keys are rejected without a usable output. Zero node/work budgets return `search_exhausted` with an initialization `unknown`; two declared proof fixtures return `proven_infeasible`. Five deliberate rehashed forgeries—initial-unit duplication, initial score, work total, work-model identity and selected objective—fail semantic validation, as does a tampered unit identity in CSV. Recomputed SHA alone does not make a bad layout acceptable.

The current **52 declared tests** were actually run and pass, including V1 semantic, persistence, install/export and invalid-input behavior. Raw commands preserve actual UTC starts/ends, exit codes, stdout and stderr. The independent 99-case oracle has its own timestamped subprocess receipt and full inputs/results.

## Improvements and negative results kept separate

All six **96/384 × seeds 0/1/2** strict two-color cases succeed in new CLI runs. Each structured candidate uses one component-orientation decision and 773 (96) or 3,085 (384) current work units; final objectives are zero and independent hard checks pass. At the same two-candidate/10,000-soft-swap settings the explicit V1-style random initializer still returns `search_exhausted` in all six cases. Structured mode performs additional initializer work, so these are equal soft budgets, **not equal total work**.

The reviewer's own 16×24 full four-color input has an independently valid Latin witness with 96 units per group, row cap 6, column cap 4 and no same-treatment adjacency. At seeds 0/1/2 the initializer still reports **unknown** after 5,000,000 / 5,000,000 / 4,999,996 work units. Those fresh runs have 1,662 / 1,704 / 1,445 completed backtracks. This is a real known-feasible general-search limit, accurately disclosed rather than relabeled infeasible.

Current `support-bitsets-v2` work differs from the earlier `domain-scan-v1` definition. No ratio between those counts is used as a speedup claim. Likewise improved hard initialization does not guarantee better soft optimization: the same original 384 seed/six-candidate/30,000-swap case worsens from the historical **0.1774598915050785** to current **0.181123999692213**. Both layouts' hard validity and costs were independently checked, the current one was actually re-solved, and the regression is recorded explicitly. Historical low-soft-score data remain available.

## Actual visual inspection

First I actually viewed the existing strict-384 feasibility, holes-96 and three-color previews before any author aesthetic defense. An earlier oversized image batch was truncated and is explicitly excluded from the viewing record.

Then the newly generated **28-page strict 384**, **7-page holes 96** and **3-page Chinese** PDFs were rendered locally with Poppler. I actually opened all **eight contact sheets covering all 38 pages**, then the full-size Chinese identity manifest, full-size 384 A–H/1–12 detail page and independently Inkscape-rendered holes SVG. No overlapping table rows, clipped page content or missing Chinese glyphs were observed in those outputs. The full 384 overview is dense, while its four 8×12 detail pages preserve readable unit IDs. The manifest preserves every technical identity through page 21. The Chinese page visibly distinguishes 样本甲/样本乙 despite their shared display label and renders 生物一 and 缓冲液空白 correctly.

Reserved holes, excluded edges, controls and the B2 fixed-unit corner are visually distinct. Short treatment codes supplement color, coordinate order is explicit, and the metric caption says plate-wide even on detail pages. Feasibility pages state the unknown/budget semantics and limit of independent counter checking. Visual evidence is a real PDF/SVG render, not a browser screenshot or physical-print claim.

## Limits and final gate

No open findings remain in this review. The software remains a bounded single-plate optimization tool, not uniform constrained random sampling or a biological-independence guarantee. Its verifier rebuilds witness arithmetic and counter consistency but does not replay/authenticate the search path. Dense multicolor cases may remain unknown; cross-platform fonts, actual assays, robot execution and physical printing are unverified. File writes are individually atomic; the whole bundle is not a cross-file transaction, as documented.

Complete new evidence is under `ops-v3-evidence/`: source binding, independent oracle and timestamped receipt, all inputs/results, workflow command log, six strict comparisons, general-search negative case and witness, objective regression, historical finding rechecks, rehashed attacks, actual installed package/exports, and `final-visual-observations.json` with the rendered pages. This final review is new evidence, not a reconstruction of lost V1 logs.
