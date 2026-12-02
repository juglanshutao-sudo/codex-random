# Development record

## V0 · Can one calibrated model expose the time shift?

Loaded the original 398 labeled UCI records. Kept all six absent horsepower entries, used the fit-only median and a missingness indicator, and excluded the model name from the regressor. Fixed regularization at 2, nominal coverage at 90%, seed at 554 and the year boundary at 1980. The historical population divides into 185 fit, 62 calibration and 62 untouched test records. The 89 later cars form the transfer test.

Executed `python -B -m unittest discover -s tests -v`. Three tests passed: data and partitions, finite-sample rank including the unachievable boundary, and point regression beating the median baseline. A direct run of `fit`, `conformal_radius` and `point` on these partitions produced rank 57 and radius 4.5506 MPG. Historical hits 60/62, later hits 57/89. The remaining gap was a reusable model file, export, and real unlabeled prediction.

## V1 · Saved model and independently inspectable rows

Added train, predict and audit commands, strict feature decoding, support warnings and distance-based abstention. The bundle contains its fitted preprocessing, parameters, source digest, fit IDs, ranked errors and 151 named test records. Source/license references and two input files ship with it.

Executed the six-command README workflow, including the cross-process save/reload checks in the suite. Seven tests passed. The original Citroën record returned 17.84999 MPG and [13.29938, 22.40061]; the 300 lb lighter teaching edit returned 18.92649 MPG. Changing all held-out targets to 999.9 left every learned and calibrated field identical. Remaining gap at V1 is how sensitive coverage and misses are to the requested level and split seed, along with independent review.

## Post-V1 / V3 deepening · Coverage level, split stability and direction of errors

Implemented `sensitivity.py` to recompute finite-sample radii on the same ranked calibration scores at 80%, 90% and 95%, for split seeds 552–556. Export includes sample sizes, rank, radius, signed miss counts and median signed error for each cohort. This work proceeded while the independent V2 review of the frozen V1 was pending.

Ran `python -B sensitivity.py > evidence/sensitivity.csv` and `python -B -m unittest discover -s tests -v`. The CSV has 30 rows; eight tests passed. At default seed/coverage, 30 future observations were above the interval and two below. The five nominal-90% future coverages ranged from 40/89 to 62/89; even the historical test had only 43/62 hits at seed 555. Repeated splits reuse the future cohort. These are sensitivity checks without independent replication populations.

## Independent review correction · Saved evidence and serving coverage

The independent V3 review reproduced all 151 point predictions with an SVD oracle, then demonstrated a flipped stored hit flag changed 60/62 to 59/62 without changing either endpoint. It also changed held-out weights to 40,000 lb and found that the audit included intervals the prediction service would withhold. The new regression tests failed on the prior reader and reporting path.

The v2 bundle stores the held-out input and a serving decision from the same support rule used by prediction. The reader recomputes the fitted point and eligibility, checks the calibrated endpoints, and validates the inclusive hit indicator. The export retains all original rows, includes the serving decision and leaves served values empty when unavailable. The summary and sensitivity CSV split raw hits from served hits, abstentions and legacy unknowns. For v1 bundles the original raw ledger and inference continue to work; the reader leaves historical eligibility unknown.

The default 60/62 and 57/89 raw hits are reproduced. With 90 held-out weights replaced, one historical and 89 future rows are declined, and the historical eligible group shows 59/61 vs 59/62 on the raw ledger. With all 151 weights replaced, both groups have zero served intervals and undefined served coverage. Fit and calibration are identical in each run. Eleven tests passed, including five distinct bundle inconsistencies through both summary and CSV, rowwise agreement with inference and readback of the legacy format. See [stress output](../evidence/support-stress.txt).

A second reviewer changed the cohort of a 1980 held-out car to historical and reproduced an exit-zero audit. The reader now checks both bundle formats against the four-digit year cutoff, positive and globally unique source row IDs, and the seeded fit/calibration/held-out membership reconstructed from those IDs. The regression flips a cohort label, shortens the year, introduces cross-partition overlap, duplicates a held-out record and swaps two IDs between fit and calibration. Both summary and CSV must fail before output for each change. Twelve tests now pass. This checks internal consistency; exact membership of all rows in the external source requires comparison with the original data.
