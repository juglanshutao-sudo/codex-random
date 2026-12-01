# Office Interval

An offline command-line workbench for a building analyst reviewing minute-by-minute room occupancy estimates. Train on earlier environmental readings, compare estimators on the following week and find the exact intervals in which the office looked vacant while occupied. A saved model also scores a new sensor CSV without access to its labels. The model estimates the state at the time of measurement.

**The light rule won.** On 9,752 later readings from this office, the five-channel classifier missed 383 occupied observations. A 377.75-lux rule learned from the same historical fit window missed 12. The lower error of that rule in this recording matters more than the apparent precision of a model probability.

| Held-out method | False occupied | Missed occupied | Balanced accuracy | Brier score |
|---|---:|---:|---:|---:|
| Calibrated five-channel logistic | 270 | 383 | 88.90% | 0.04654 |
| Fit-optimized light threshold | 52 | 12 | 99.37% | — |
| Calibrated light-only logistic | 233 | 5 | 98.37% | 0.01781 |

Balanced accuracy averages occupied recall and vacant recall. Lower Brier score indicates better mean squared probability error. The hard rule predicts occupied when light is at least the threshold. The logistic control gives the light-only estimator the same training and calibration procedure as the full model. The optimized rule and the logistic model use different boundary selection procedures, as specified in the charter.

## Run

Tested with Python 3.12.14. In a virtual environment, install the pinned training dependencies with `python -m pip install -r requirements.txt`. All subsequent commands run locally. No network or credentials needed.

```sh
python office.py run --out results/baseline
python office.py predict --model results/baseline/model.json examples/readings.csv
python office.py run --feedback examples/demo-feedback.csv --out results/feedback-demo
python -B verify.py
```

Each run requires a fresh destination. It writes a portable JSON model, report with calibration bins, daily confusion counts and episodes of consecutive same-type errors. The demonstration patch intentionally flips one fit label to exercise retraining. It has no independent verification and is excluded from the headline results. Replace it with a CSV of separately verified historical corrections for real review. Columns are date, original, replacement. The command rejects duplicate dates, stale originals and edits outside the fit period. It records each accepted change in model.json. Preserve the original archive.

Prediction input uses date (YYYY-MM-DD HH:MM:SS in source clock), Temperature (°C), Humidity (%), Light (lux), CO2 (ppm) and HumidityRatio (kg water vapor/kg air) in the exact order shown in [the real sample](examples/readings.csv). Each result includes the occupied probability, decision at 0.5 and five additive contributions to calibrated log odds. Contributions are relative to the historical feature means and reflect fitted associations. Correlated humidity measurements make individual terms particularly difficult to interpret causally.

For 2015-02-13 14:09 the full model estimated 0.49628, predicted vacant and began a 168-observation missed-occupancy episode extending through 16:56. All 168 source labels indicate occupied. In its opening observation light contributed +16.03 log odds while temperature contributed −6.80, against a base of −9.02. See the [two recorded predictions](evidence/example-predictions.jsonl) and [all 67 episodes](evidence/original/episodes.csv). Start/end are point timestamps. Missing observations or gaps longer than 90 seconds break episodes. Empty daily balanced-accuracy fields indicate an absent class.

## What this checks

A single office contributed this public corpus. Minute-adjacent observations share room conditions. The earliest nominal test file joins historical fitting because the entire last file remains the fixed forward assessment. No date or target enters the feature vector. One full calendar day separates fitting and calibration, followed by more than 29 hours between calibration and evaluation. The calibrated model still fails during sustained periods. A single week cannot establish suitability in another office, under different lighting schedules or for safety-critical controls.

Read [the original charter](docs/charter.md), [source and usage investigation](docs/sources.md), [stage record](docs/stages.md) and [machine-readable results](evidence/original/report.json). The public archive and its derived sensor examples are attributed to Luis Candanedo under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This package distributes no pictures, names of occupants or data about individual identities. Inference and retraining have no per-call service cost.
