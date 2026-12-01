# Development record

## V0 · Can one calibrated model expose the time shift?

Loaded the original 398 labeled UCI records. Kept all six absent horsepower entries, used the fit-only median and a missingness indicator, and excluded the model name from the regressor. Fixed regularization at 2, nominal coverage at 90%, seed at 554 and the year boundary at 1980. The historical population divides into 185 fit, 62 calibration and 62 untouched test records. The 89 later cars form the transfer test.

Executed `python -B -m unittest discover -s tests -v`. Three tests passed: data and partitions, finite-sample rank including the unachievable boundary, and point regression beating the median baseline. A direct run of `fit`, `conformal_radius` and `point` on these partitions produced rank 57 and radius 4.5506 MPG. Historical hits 60/62, later hits 57/89. The remaining gap was a reusable model file, export, and real unlabeled prediction.

## V1 · Saved model and independently inspectable rows

Added train, predict and audit commands, strict feature decoding, support warnings and distance-based abstention. The bundle contains its fitted preprocessing, parameters, source digest, fit IDs, ranked errors and 151 named test records. Source/license references and two input files ship with it.

Executed the six-command README workflow, including the cross-process save/reload checks in the suite. Seven tests passed. The original Citroën record returned 17.84999 MPG and [13.29938, 22.40061]; the 300 lb lighter teaching edit returned 18.92649 MPG. Changing all held-out targets to 999.9 left every learned and calibrated field identical. Remaining gap at V1 is how sensitive coverage and misses are to the requested level and split seed, along with independent review.
