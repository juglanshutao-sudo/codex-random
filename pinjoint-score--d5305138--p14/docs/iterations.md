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
