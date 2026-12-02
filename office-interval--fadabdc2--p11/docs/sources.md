# Workflow and source notes • reviewed 2026-12-01

## Ground truth and permission

Luis Candanedo (2016), Occupancy Detection, UCI Machine Learning Repository, DOI 10.24432/C5X01N. UCI states that the target is binary occupancy independently determined from timestamped pictures at one-minute intervals. It specifies lux, humidity, CO2 and temperature units and lists CC BY 4.0. The provided ZIP contains three CSV-formatted text files with an unnamed row ID before the declared date column, five predictor fields, and the target. The ZIP here is unmodified. Our derived sample selects two sensor rows, omits ID/label and retains the original units. Reports, model and explanations derive from those readings. The binary target does not distinguish one occupant from multiple occupants. No image or identifying record was retrieved.

[Dataset record](https://archive.ics.uci.edu/dataset/357/occupancy+detection) · [Direct archive](https://archive.ics.uci.edu/static/public/357/occupancy+detection.zip) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Existing investigation

Candanedo and Feldheim's study “Accurate occupancy detection of an office room from light, temperature, humidity and CO2 measurements using statistical learning models” investigated these inputs in Energy and Buildings 112. In the originating R analysis, the authors read each file independently, compute seconds-since-midnight and weekday covariates, graph channels by time and compare confusion matrices on both tests. This establishes a real model comparison and inspection workflow. Our implementation retains temporal inspection and adds a light-only decision rule, one-directional time assessment and episode exports. Schedule-derived features could memorize local working hours, so the preregistered model uses the five environmental channels only. A reviewer wishing to amend historical labels is an inferred usage scenario; there was no interview or live deployment.

[Author's Model Development.R](https://github.com/LuisM78/Occupancy-detection-data/blob/master/Model%20Development.R) · [Paper](https://doi.org/10.1016/j.enbuild.2015.11.071)

## Two methodological references

The scikit-learn cross-validation guide's time-series section describes how temporal autocorrelation violates assumptions behind shuffled K-fold, and how forward splits keep training observations before a later assessment. We checked actual timestamps, which place datatest before datatraining, despite the names. A three-block chronological experiment with one final assessment is narrower than rolling repeated evaluation.

[Time-series validation](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-of-time-series-data)

The probability calibration guide requires separate observations to fit a post-hoc calibration function for an already fitted estimator. It notes that proper scores also reflect discrimination. We fit a regularized scalar sigmoid on a separate two-day window, emit reliability bins with counts and record Brier loss. Empty bins carry null values. The two-day calibration window is a weak basis for extrapolation.

[Probability calibration](https://scikit-learn.org/stable/modules/calibration.html)

## Reproduction

Archive SHA-256 is `4ae3f46aa98eedff564a9f6924d1635173e2fd2c816004342a9be93076d3a81a`. Original measurement collection was in February 2015. The repository record dates the contribution to 2016. The checked source material informed the design; no authors' R code is bundled. Python, NumPy, scikit-learn, SciPy, csv, zipfile, curl and SHA-256 were used directly. Python and scientific libraries retain their respective licenses.
