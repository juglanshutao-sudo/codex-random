# Development record

## V0 · Geometry and independent observer-image spike

**Question.** At a fractional center, do exact circular weights conserve area and agree with another implementation on a real stellar image? We measured the pinned M67 plate at (225.25, 254.125), radius 4.3. A cutout evaluated with Photutils yielded raw sum 442525.23768543196. A separate full-image SEP calculation returned 442525.2376854321. The absolute difference was 1.16e-10 and the measured area agreed with πr² to the displayed precision. This established the weighting convention before adding sky subtraction. Reproduce with `python evidence/v0_probe.py M6707HH.fits`. [Probe result](../evidence/v0.json)

## V1 · Measurable, inspectable cards

Implemented FITS plane selection, integer/null scaling through Astropy, DQ masks, per-source CSV overrides, coordinate origin selection, exact aperture integration, center-selected clipped sky, separate missing-area accounts, optional pixel ledgers, deterministic text/CSV/JSON, mixed-source status codes and contextual input errors. The program bounds its work to on-image cutouts so a distant source generates a missing result.

Executed `python -B verify.py --m67 M6707HH.fits` in Python 3.12.14 on Linux. All 20 checks passed. SEP agreed with both real WFPC2 measurements and all three M67 measurements within 1.17e-10. A five-pixel 300-unit injected source was recovered at exactly 300, and the measurement dropped to 240 when its 60-unit pixel was masked. Other checks include nonfinite and BLANK data, a +4000 uniform sky shift, actual cropped areas, null fluxes and truncated FITS handling. The fully offline variant runs 18 checks. [Verification](../evidence/verification.json) · [Observed WFPC2 cards](../evidence/wfpc2.json) · [Observed M67 cards](../evidence/m67.json)

**Open gap.** A large number of retained sky pixels may still come from a spatially biased region. The JSON records the evidence required to inspect that case, but V1 lacks an automatic directional diagnostic. Independent review is pending. Tests establish arithmetic and representation for these fixtures and inputs, not astrophysical accuracy for arbitrary images.
