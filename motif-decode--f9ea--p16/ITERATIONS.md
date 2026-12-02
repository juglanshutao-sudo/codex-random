# Iterations and verification

The tests run under CPython 3.12 on Linux. There are no runtime dependencies outside the standard library. The model and exported metrics are ordinary JSON. Original performer timing, generated tempo siblings and generated circular shifts are identified separately.

| Stage | Target and change | Measured evidence | Remaining issue |
|---|---|---|---|
| V0 | Test whether relative timing preserves a real phrase after global speed changes. Read seven real GMD onsets, compare consecutive log ratios to another shape. | `python3 evidence/v0.py` produced a same-family distance of 4.90e-8 and a different-shape distance of 1.338. See [raw measurement](evidence/v0.txt). | A single comparison cannot establish a vocabulary or rejection boundary. |
| V1 | Fit a supervised group-balanced centroid classifier in normalized log coordinates. Save and reload JSON, assign a winner or unknown, and expose thresholds and a nearby stored clip. | 45 held-out rows covering 15 base recordings. Of 9 independent known recordings, 8 were classified correctly. All 6 selected unknowns were rejected. [Row results](evidence/v1-evaluation.json), [accepted example](evidence/v1-prediction.json), [rejected example](evidence/v1-rejection.json), [version hashes](evidence/v1-fingerprint.txt). | One skip recording falls outside the radius. The closest saved group representative can differ from the closest training take. V1 assumes a common starting tap. |
| V2 | Independent reviewer /root/p15 supplied a group with two common takes and an exact third variant. The representative lookup missed the exact variant. A damaged saved negative radius silently triggered rejection. Store every training example, without changing group weights, and validate imported class vectors, threshold signs, dimensions, examples and calibration group counts. | Reviewer replayed the exact third variant and obtained its ID. A negative radius now gives exit code 2 and a field-specific diagnostic. The reviewer independently decoded all 30 MIDI sources and checked the 180 recorded intervals. [Review](../_lab/batches/20261201-f9ea0616/reviews/P16-review.md), [evaluation](evidence/v2-evaluation.json), [hashes](evidence/v2-fingerprint.txt). | A correct rhythm starting from another beat still failed. The inspected loops justify an optional cyclic matching mode. |
| V3 | Compare a phase-anchored model with an independently fitted cyclic model. Fit each group and class by aligning its samples to a center before averaging. Calibrate group holdouts with the same alignment and compare each query in all six possible orientations. Preserve the anchored mode for classes distinguished by downbeat and include both rotation offsets in explanations. | On 54 derived rotations of the 9 known recordings, correct rose from 31 to 48, rejections fell from 23 to 6, and neither model returned an incorrect known label. All 36 rotations of 6 unknowns were rejected in both modes. On original starts both achieved 8/9 known and 6/6 unknown. [Protocol](evidence/phase-protocol.md), [before](evidence/phase-before.json), [after](evidence/phase-after.json), [13 regression checks](evidence/v3-tests.txt), [hashes](evidence/v3-fingerprint.txt). | One skip phrase has a log-domain RMS distance of 0.135 against the fitted 0.12 radius. Estimates are conditional on the selected excerpts. |

## Reproduce the comparison

```sh
python3 -m unittest -v
python3 run.py train --phase anchored --out anchored.json
python3 evidence/phase_probe.py anchored.json > anchored-shifts.json
python3 run.py train --phase cyclic --out cyclic.json
python3 evidence/phase_probe.py cyclic.json > cyclic-shifts.json
cmp evidence/phase-before.json anchored-shifts.json
cmp evidence/phase-after.json cyclic-shifts.json
cmp model.json cyclic.json
python3 run.py evaluate --phase cyclic --out my-evaluation.json
cmp evidence/v3-evaluation.json my-evaluation.json
```

All tuning constants were retained for the comparison. Calibrating against fifteen small, selected training groups does not determine a population false-accept rate. Known phrase families that differ only in start position become indistinguishable in cyclic mode; a tied match is rejected, and training with anchored mode retains the difference. Audio onset detection, missing taps and gradually changing tempo lie outside this six-interval input model. Retraining on a user's own independently grouped data directly tests its local vocabulary and mismatch rates.
