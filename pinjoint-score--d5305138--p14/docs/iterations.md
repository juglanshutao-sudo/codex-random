# Actual iteration record

## V0 — contact failure probe (executed)

Goal: test whether a moved root can preserve a planted foot by snapping the endpoint after posing. Protocol was frozen in design.md first. Executed `python3 tests/v0_probe.py`; expected exit 1. The 1.0 calf length became 1.6124515496597098 (error 0.6124515496597098). Raw trace: `evidence/v0-naive-contact.txt`. This rejects the baseline; it is not an intentional defect in the production implementation.

Actual change: replace position-snapping with relative joint variables / forward reconstruction, CCD with in-iteration limits and contact-priority root reconciliation. The known-answer test now reaches feasible pins without stretching, and impossible root requests cause root correction.

Remaining: author full clips, complete persistence/editing/export and validate rendered media.

## V1 — complete authoring and export (executed)

Implemented readable validated schema, CLI keys/delete/contact/limits/rig/stage, 4-chain cutout rig plus arbitrary extra chains, task-space curves, deterministic prefix solve for range exports, constraint residual statuses, both root priorities, rigid scene graph with three materials, SVG/PNG/GIF/MP4/contact sheet exports, transactional overwrite, saved recipe/settings/hash and replay. Added three original shorts.

Actual authoring refinement: first wave keys crossed arm length by 0.013 units on 5 frames; first bow keys approached elbow flexion bounds with up to 0.020 units residual on 36 frames. Those raw prototype audits and contact sheets are retained under `evidence/prototype/`. Revised task-space keys, then recomputed all production frames: all three final clips have zero unresolved chain samples. This is an authored movement refinement, not a hidden target projection.

Validation: 13 tests in `evidence/tests-v1.txt`; actual CLI edit/save/reopen/range workflow with exact pose and SVG replay in `evidence/workflow-v1.json`; all final media and decoded-frame inspection described in `docs/owner-report.md`. `tools/build_examples.py` is the reproducible full build.

Remaining: V2 independent review and V3 actual deepening. No independent approval has been claimed.

## V2 — independent review

Pending root-assigned review of an immutable source target. No findings or approvals fabricated. Root manages review assignment and Git revisions.

## V3 — proposed substantive direction

Reusable partial-gesture clips and contact-aware composition: extract selected target tracks; remap their time into a score; preserve explicit root/contact ownership; reject accidental contact discontinuities or report them before export. Value: turns isolated gestures into a reusable authored performance workflow. Must compare newly composed output against direct score authoring and preserve replay/range invariants. This is a proposal, not implemented in V1.

## V2 — author correction after actual independent review (2026-12-02)

The earlier pending state above records the V1 handoff. The independent creative reviewer subsequently reported two Important findings: NaN residual/rotation passed the audit, and `render --force` accepted an unrelated directory with an ordinary manifest filename and removed its precious file. Read the actual reports and recovery-probes-01 inputs, froze `docs/v2-design.md`, then reproduced both defects before changes.

Actual correction: strict complete numeric/structure validation before audit reductions, strict JSON constants, additional reported/source/geometry consistency checks; complete export identity/content/inventory verification before overwrite and again before publication, with foreign files/directories and symlinks protected. Same reviewer NaN inputs now exit 2; the synthetic foreign fixture exits 2 with all original hashes preserved. Additional isolated fixtures test valid replacement, marker-only input, edited generated files, traversal, symlinks, empty foreign directories, incorrect metadata and late foreign additions.

Raw red/intermediate/green evidence is separate under `evidence/v2/`. The original reviewer documents remain unchanged and findings remain pending independent recheck. Details: `docs/v2-corrections.md`.

## V3 — reusable gesture composition implemented (2026-12-02)

Read official Blender NLA timing/blending/hold workflow as recorded in `docs/v3/design.md`, wrote the design before code, and executed a rejected solved-point-blending probe: unit bone length became 0.70710678. Production instead composes normalized end-goal tasks before rigid IK.

Added self-contained clip/plan schemas, local clip editing, named ordered layers, retiming, replace/additive weights and fades, root/rotation channels, hold-forward, compatible chain mapping, discrete contact ownership and explicit reject/earlier/later policy. Compiled scores retain the complete editable plan with a nonrecursive hash. New actual performance combines four layers from three existing motions on changed arm proportions; negative ownership-conflict and overreach compositions retain their failed diagnostics.

Actual validation: 23 tests passed; new 9-second/216-frame MP4 and GIF fully decoded; 2-second/48-frame overreach MP4 decoded; new rendered sheet and video frames opened for inspection. Reopened-plan recompilation is byte-identical; a nonaligned 77-frame range equals full-score selection; replay poses and representative SVG match exactly. All original V1 output hashes remain unchanged. Reports and exact commands: `docs/owner-report-v3.md`, `evidence/v3/results.json`, `workflow-commands.json`, `final-verification.json`.

Package/provenance version is 1.1.0. Remaining: independent V2 finding closure and independent V3 assessment. No approval is self-issued.
