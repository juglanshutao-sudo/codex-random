# Replication protocol

Run from the project root with Python 3.10+ and the standard library.

1. Verify `sha256sum data/*` against the three file digests in [attribution](../data/ATTRIBUTION.md).
2. Run `python -B -m unittest discover -s tests -v`. Core tests exercise corrected ranks/ties to attainable levels, all 398 parsed rows, six missing predictors, disjoint partitions and regression against a training-only median. Workflow tests mutate every held-out label, require identical learned and calibrated parameters, and check 151 exported intervals against observed targets.
3. Run `python -B mileage.py train --out /tmp/mileage-classroom.json` and `python -B mileage.py audit /tmp/mileage-classroom.json --by-year`. Under the default split expect 60/62, 57/89 and half-width 4.551 MPG. Compare the fitted parameters or the output to the shipped reference. Minor floating-point differences between Python/platforms may affect the last decimal places.
4. Run both saved-car examples from the README with the newly trained bundle. Compare prediction and bounds to two decimal places. Change `model_year` to 2025 and observe abstention; remove `horsepower` and observe the imputation warning; remove `weight` and observe nonzero exit.
5. Run `python -B mileage.py train --coverage .999 --out /tmp/mileage-impossible.json`. The 62 calibration scores allow at most 62/63 nominal coverage with a finite threshold. Expect exit 2 before a new model is saved.

The CSV contains labels because it is an audit artifact. The JSON inference path rejects the target field. Altering the weight of an individual record tests model sensitivity and does not identify a causal effect.

For the coverage diagnostic, run `python -B sensitivity.py > /tmp/mileage-sensitivity.csv`. Compare to [the shipped CSV](../evidence/sensitivity.csv). Each seed/partition has nondecreasing ranks, half-widths and hit counts as the nominal level rises. Hits + below + above = partition size. At seed 554 and 90% the historical miss directions are 1 below / 1 above; the later directions are 2 below / 30 above.

For the serving contract run `python -B support_stress.py` and compare with [the saved output](../evidence/support-stress.txt). Replacing selected held-out weights exercises both a mixed cohort and a cohort receiving no intervals. For every summary row, served_n + abstained + unknown equals the raw sample size. The raw errors include unsupported cases. The v2 CSV carries empty served fields for abstained rows. Legacy v1 rows are retained with unknown eligibility. Tampering with a stored endpoint, point estimate, hit flag or serving decision makes both the audit and its CSV export fail before emitting results.

Both bundle versions require a four-digit held-out year consistent with its cohort and unique positive row IDs across all splits. Replaying the recorded seed validates historical fit, calibration and held-out membership. The source digest and the original data provide the external reference for completeness.
