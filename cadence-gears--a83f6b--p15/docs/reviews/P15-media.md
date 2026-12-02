# P15 independent mixture and ride audit

Reviewer `media`, 2026-12-01. Product owner P15. Reviewed frozen commit `5705e508` with `git archive` into a fresh directory. Python 3.12.14, NumPy 2.3.5 and SciPy 1.17.0. Only the product CLI was used for training, prediction and correction. Reference calculations used csv, NumPy and SciPy without importing product modules.

## Calibration and held-out ride

Ran `python cadence.py fit examples/calibration.csv bike.json --bands 4`, then `python cadence.py infer bike.json examples/holdout.csv bike.csv` in a separate process. The two telemetry files independently contain precisely time, speed and cadence. The generator uses distinct RNG seeds 1123 and 7241, different cadences, schedules and sensor error. Labels and transition truth are only in the separate truth file used after inference. The simulator shares its intended bicycle ratios across calibration and test.

For the 380 raw calibration observations, I independently recomputed log(speed / (0.06 × cadence)) and selected stable consecutive observations. The 374 retained observations gave log likelihood 626.393164938116 under SciPy logsumexp, matching the persisted 626.3931649381168. The fitted means represented 3.04602, 4.19102, 5.42090 and 5.67819 m/revolution. An independent expectation and maximization step moved any log mean by at most 0.00000291 and any mixture weight by 0.0000224. All four standard deviations reached the stated floor of 0.015. Sorted identifiers and the training-file hash survived readback.

Joining CSV rows by timestamp gave 143 correct assignments and four abstentions on the 147 clean records. Coverage and all-eligible accuracy were 97.28%, selective accuracy was 100%. A nearest-center reference calculated directly from the raw speed and cadence assigned 147/147. The reference model's higher clean coverage belongs in the comparison. Truth transitions at 28, 64, 94 and 125 s matched reports at 30, 66, 96 and 127 s. Across all 269 rows, observed 213 assigned, 16 ambiguous, 16 outside, 10 coasting, 5 stopped, 5 low signal and 4 missing.

## Correction, alternate calibration and failure cases

Ran `python cadence.py label bike.json G2 '50/25 or 34/17 – corrected' bike-corrected.json`, then inferred the same holdout in a fresh process. All model fields compared equal after replacing that single label. Exactly 75 G2 prediction labels changed, and every other cell compared equal across the two reports.

Generated a second simulator independently with centers 2.75/3.75/6.25 m per turn and irregular timestamp increments. For calibration, RNG seed 991, 149 rows in blocks of 55, 35, 12, 17, 30, with log noise SD 0.007. For the blind ride, RNG seed 231, 70 rows in five different ordered blocks, log noise SD 0.01. Fresh CLI fit retained 144 rows. Fresh inference assigned 70/70 correctly and confirmed all four shifts, with delays 2.75, 2.25, 2.00 and 2.25 s.

A separate 19-row ride used G1 at times 0, 1, 2 s, G2 at 3, 4.999, 5, 6 s, then a four-second gap, a coast, a geometric midpoint of the two upper centers and a 30 m/revolution outlier. The sole recorded shift was G1→G2 at 5 s. The midpoint was ambiguous at posterior 0.601362, while the outlier was outside with posterior 1.0. No shift bridged the gap or coast. A 25-row stopped/coasting ride produced zero shifts. Fit rejected 36 identical observations with two requested bands, and five sparse observations, each with a distinct actionable error. Inference rejected duplicate timestamp 0 on CSV row 3 and created no output file.

## Decision

Pass for the stated retrospective synthetic use case. No corrective action required from owner P15 on this revision. Ten of ten shifted-scale records were confidently assigned despite wrong gear truth, and sensor lag produced eight rejected rows plus eight assignments. The project identifies both limits. The results give no empirical accuracy estimate for real synchronized drivetrain hardware.
