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

## V3 · paired interval review on frozen scores

Retested V2 from the command line. Six malformed portable models fail before printing any prediction. Extra and missing feedback cells both produce a field-count error and leave the requested destination absent. The valid demo patch still alters weights and preserves its audit record.

The original R analysis inspected time plots and separate confusion matrices. To identify occasions when a particular method won, the new `diagnose` command aligns both frozen decisions and the source label on every future timestamp. It produces 54 maximal same-direction disagreement intervals, a 615-row trace and five model-input sensitivity checks. The original model SHA-256 remains `53949edd628abebd5e6f5314f8f79095c9e10889b478d1a4f0b5bb79da42cd35`; the report SHA-256 remains `82d63aedaaaf2abcf7b9089de4ec14140678f1fccbbd3dc8bb85e0450d3ef876`. This stage is a post-hoc inspection of the original holdout and supplies no new evaluation sample.

Light alone was correct on 602 disagreements; the five-channel classifier alone was correct on 13. Both failed on 51. In the 168-reading February 13 interval the light rule matched every occupied label. On February 15, 11:22–11:23:59, the full model correctly rejected three vacant readings above the light threshold. Replacing only the temperature input with its fit mean reverses the opening decisions in both intervals, helping in the first and hurting in the second. Altering correlated features independently can create unobserved conditions. These model responses cannot determine the physical cause of a failure. [Paired output and provenance](../evidence/diagnostics/comparison.json)

Reproduction: `python -B office.py diagnose --out /tmp/office-interval-review` with a fresh destination. `python -B verify_diagnostics.py` independently computes both decisions from primitive scalar arithmetic and the source ZIP, replaces each numeric field directly in 48,760 model evaluations and checks both the raw trace and every episode boundary. `python -B verify.py` applies that cross-check to a newly generated export and the bundled evidence in addition to the V1–V2 suite. The alternate implementation performs numerical cross-checking; independent review authorship is recorded in the V2 review.
