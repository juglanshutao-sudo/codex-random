# Stage log

## V0 • real light-only spike

The charter fixed the last file as the untouched final assessment and asked whether additional channels could beat light alone. Directly downloaded the original UCI ZIP, verified terms, unpacked in memory and sorted by actual timestamps. A standalone exhaustive fit-only search found a 377.75 lux threshold with 1.515% balanced fit error. Only 10 of 2,014 calibration readings were wrong. February 8 (1,440 readings) was held out as a buffer. The substantial performance of light alone justified keeping it central.

Run `python -B evidence/v0_probe.py` and compare [raw spike output](../evidence/v0.json).

## V1 • trained model and review loop

Built the offline training, calibration, inference, episode export and fit-label patch workflow. Fit 7,354 rows, calibrated on 2,014 and assessed the future 9,752 exactly once for the preregistered comparison. Fit standardization and logistic weights only on the fit portion. Learned the monotone light threshold by minimizing balanced error over training splits, with the lowest cutoff on ties. Fit a separate light-only logistic control for the like-for-like probability comparison. The five-channel classifier's 0.8890 balanced accuracy fell below the threshold's 0.9937 and the light-only logistic's 0.9837. The ambitious target failed on both error rates. February 13 alone contributed 228 missed occupied readings.

Ran `python -B verify.py`. The verifier refit the model in a fresh directory and independently recomputed all 9,752 final classifications with scalar arithmetic directly from archive columns and the serialized model. Confusion [TN, FP, FN, TP] = [7433, 270, 383, 1666]. Episode counts reconciled to 653 errors in 67 intervals. Checked contribution reconstruction, two real examples, one explicitly simulated patch, fresh-destination behavior, forbidden feedback dates, stale labels and nonfinite input rejection. Counts and scores describe a single future block. The run also cross-checks baseline counts against the shipped evidence.

Open limits: threshold transfer across lighting regimes, causal attribution under correlated inputs, independently reviewed corrections and multiple-office external validation. No automated detector can verify that an operator-supplied replacement is true.

## V2 · portable models and correction records

Reviewer alpha found that a one-feature identifier list with retained five-feature scaling and coefficient arrays produced contradictory predictions and explanations. The original CLI returned success on the added regression. The model reader now validates feature membership and uniqueness, vector dimensions, finite numeric types, positive scales and scalar coefficients before emitting any prediction. It also rejects extra or missing fields in a correction row, reporting the CSV line. Applying a rejected correction leaves no run directory. The full suite replayed all 9,752 later readings and all 67 error episodes; the measured confusion matrix remained [7433, 270, 383, 1666]. The work was implemented by the integration agent for independent recheck. [Review with reproduction](reviews/P11-alpha.md)
