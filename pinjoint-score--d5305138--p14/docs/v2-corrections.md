# V2 — independent findings and author corrections

Date: 2026-12-02. The original `creative-v1.md/.json` and reviewer evidence remain unchanged. This document records author reproduction and fixes; **P14-CR-001 and P14-CR-002 remain pending independent recheck by the original reviewer**.

The protocol was written before production changes in [v2-design.md](v2-design.md). All unsafe-directory probes use isolated, synthetic fixtures inside owner evidence or a temporary directory. No unrelated real directory was used as a destructive test.

## Same-input red → green

The two pose inputs are byte copies of the reviewer's `recovery-probes-01/nan-residual` and `nan-rotation` fixtures. The foreign-directory case recreates the reviewer's generic-manifest-plus-precious-file boundary with synthetic data.

| Finding / exact risk | Red on V1 | Green after correction | Evidence |
|---|---|---|---|
| P14-CR-001: `right_arm.residual = NaN` | CLI audit exit 0, `passed=true` | CLI exit 2; forbidden JSON number rejected before certification | `evidence/v2/{red,green}/nan-residual.*.txt` |
| P14-CR-001: `frame.rotation = NaN` | CLI audit exit 0, `passed=true` | CLI exit 2; forbidden JSON number rejected before certification | `evidence/v2/{red,green}/nan-rotation.*.txt` |
| P14-CR-002: unrelated directory with ordinary `manifest.json` and `precious.txt` | CLI render exit 0; original inventory replaced, precious file lost | CLI exit 2; both original files have identical before/after SHA-256 | `evidence/v2/{red,green}/results.json` |

Actual commands that created the preserved phases:

```bash
python3 tools/v2_regression_probe.py --phase red
# Run on V1 before corrections; do not overwrite this historical phase.
python3 tools/v2_regression_probe.py --phase green
# Run after corrections; do not overwrite this historical phase.
```

To reproduce on the current source, choose a fresh phase name:

```bash
python3 tools/v2_regression_probe.py --phase reviewer-rerun
python3 -m unittest discover -s tests -p 'test_review_fixes.py' -v
```

The probe intentionally refuses an existing phase directory. Per-command argv, exit status, stdout/stderr and fixture hashes are retained. Historical red observations cannot be regenerated from fixed production source without selecting the historical revision; the root agent manages revision selection.

## P14-CR-001 correction

`pinjoint/audit.py` now validates complete pose structure before any reductions. Relevant numeric fields require finite real values, excluding booleans and strings; vectors must have the exact expected lengths; frames and iteration counts must be nonnegative integers; residuals and distances must be nonnegative; boolean fields require actual booleans. Frame/iteration/time, requested and actual root, rotation, every chain's points/angles/targets/residuals/reach/distance and the contact summary are covered. Nonfinite numeric extras are also rejected. Source score and thresholds are validated, and overflow in derived checks fails the audit.

Malformed input produces failed checks and structure errors, without valid-looking geometry metrics. CLI ingestion rejects nonstandard JSON constants such as NaN/Infinity. Direct Python API calls are still independently protected, so bypassing JSON parsing does not bypass the audit.

The audit independently reconstructs geometry and compares reported angles, source rotation, distance, chain reach, target/residual declarations, root correction and contact summary with source/coordinates. It does not treat a claimed residual as evidence that a target was reached.

`test_nonfinite_and_wrong_numeric_types` visits every numeric leaf in a valid frame and replaces each with NaN, positive/negative infinity, boolean, numeric string and null, then checks failure. It also checks malformed frame structures. The complete actual mutation count is recorded in `evidence/v3/final-verification.json`.

## P14-CR-002 correction

`verify_existing_export` in `pinjoint/export.py` verifies a complete, consistent export before authorizing replacement:

- Recognized schema, required artifacts and typed saved settings/timing metadata.
- Valid source recipe, strict pose structure, source recipe SHA-256 and saved audit summary.
- Every listed file's size and SHA-256, using an allowlist of generated paths.
- Exact inventory of files and directories; no foreign additions, symbolic links or path traversal.
- Frame counts and the saved frame grid/range; presence of the selected export formats.

A filename or marker alone is never sufficient. The validator is an ownership/content-consistency check, not a cryptographic statement about who created a manifest. It intentionally refuses a generated directory after a user has mixed in external files, even when the rest is valid.

Validation happens before rendering and again immediately before publication. A destination that appears, disappears or changes during rendering is rejected. A verified previous export is held beside the destination until the replacement rename succeeds; publish failure attempts to restore it. This is a local single-writer workflow, not a lock against a hostile concurrent filesystem actor.

Targeted fixtures actually exercised:

| Fixture | Observed result |
|---|---|
| Generic manifest / format-only marker | Rejected; all original bytes preserved |
| Genuine export | Replacement succeeds |
| Genuine export plus precious file / empty external directory | Rejected; additions preserved |
| Modified generated `audit.json` | Rejected |
| Manifest `../precious.txt` entry | Rejected; outside sentinel unchanged |
| Generated file symlink / destination symlink | Rejected; originals and outside sentinel unchanged |
| Float frame count / inconsistent audit summary | Rejected |
| External file added while rendering | Rejected at publication; old export and new external file preserved |
| Foreign destination first created while rendering | Rejected; new directory and its external file preserved |

These checks are in `tests/test_review_fixes.py`; full final suite output is `evidence/v3/tests-final.txt`. Earlier red and intermediate logs remain in `evidence/v2/`.

## Preservation and status

Before corrections, all original `outputs/wave`, `outputs/bow` and `outputs/step` files were hashed into `evidence/v2/v1-artifacts-before.json`. The final V3 verification compares each original path again; there are no missing or changed files. V3 exports live in their own directory. Review findings have not been edited or self-closed.
