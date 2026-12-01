# Research record

## V0 · branch and measurement feasibility

Frozen protocol in PROTOCOL.md. A circular-angle probe at ±0.1° across the seam produced signed corrections of −0.8 and +0.8 minutes where subtraction without wrapping gave +1439.2 and −1439.2 minutes. Run `python3 v0_probe.py` to reproduce `evidence/v0.txt`. Retrieved JPL monthly hour angles and DUT1 from a Dec 2026 service snapshot. It uses observed Earth orientation for the 2024–25 sample.

## V1 · paired daily experiment

The CLI solves Kepler's equation by Newton iteration and exports two model predictions plus their signed difference for each date. The default 14,610-row run rejects H1 and supports H2 on its 13 prespecified dates. Six tests exercise analytic identities, ephemeris unit conversion, leap day, solar seasons and branch behavior. Preserve primary evidence across further analysis.

## V2 · independent review and correction

Three reviewers worked from frozen revision 37ba40dafd35d454ffbfa6fed23257cde4903ddd. The method and literature reviewers found the individual eccentricity and tilt sweeps missing from the archived experiment. Implemented the four-way daily sweep for 2024, including the non-additive interaction. Added a regression test for both seasonal amplitudes and a dated February checkpoint supplied by the reviewers. Saved every row in evidence/controls.csv. The independent method reviewer used a fixed 23.439° for its tilt-only sweep. Here the default uses USNO's date-specific 23.439° − 0.00000036° × days, accounting for the few-thousandths-of-a-minute range difference. [Method report](../_lab/batches/20261201-fen-781d/reviews/P01-method.md) · [Literature report](../_lab/batches/20261201-fen-781d/reviews/P01-literature.md)

## V3 · independent validation over a seasonal cycle

The reproducibility reviewer noted that the dated sample missed the worst 40-year-grid date. Added the raw Horizons forecast for that date and a separately archived daily 2023 table of historical epochs. seasonal.py checks completeness, compares both models, measures 12 monthly error distributions, and linearly interpolates four seasonal crossings. Commands in README reproduce all raw tables. The acquisition script retains both the observing geometry and UT1 correction settings. Eight unit tests passed, and all nine primary and secondary numeric output files matched a clean replay byte for byte. The included figure renders the held-out series. Independent final retest is assigned separately. [Reproducibility report](../_lab/batches/20261201-fen-781d/reviews/P01-repro.md)
