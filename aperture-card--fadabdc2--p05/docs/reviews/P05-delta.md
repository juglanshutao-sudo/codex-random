# P05 independent review, delta

**Verdict — findings to resolve in CSV input handling.** The photometric results passed independent numerical checks on both real observations, including the clipped edge. The two observed CSV parsing issues affect the reliability of automated ingestion and exit codes.

I extracted aperture-card--fadabdc2--p05 from `5d7978e5681575eb18c6e79187935361328f5378` with git archive into /tmp/fad-delta-p05. I read the charter, observing notes, README, aperture_card.py and verify.py. The reviewed implementation SHA-256 was `addb8b780c68d9fc579002ef24ba2706fa9662692d5e70e069803272eb777dd5`. Linux x86-64, CPython 3.12.14, NumPy 2.3.5, Astropy 7.2.4, Photutils 2.3.0, SEP 1.4.1, SciPy 1.17.0. All Python commands used /tmp/apcard-fad-venv/bin/python.

## Measurements

- `python -B verify.py --m67 /tmp/apcard-m67.fits` passed all 20 checks. `python -B evidence/v0_probe.py /tmp/apcard-m67.fits` returned 442525.23768543196 for M67-A vs 442525.2376854321 from SEP, difference 1.1642e-10. The supplied 40 × 40 WFPC2 SCI plane is part of the original file with SHA-256 `ea06ee30b28f1ea2e8ca62c5289756763b7f41356d7fa3291dbc346e2ed34e94`. The external 1059 × 1059 M67 plate hash is `b213e11a44a23d09ff48a42165479d21ef63620531c917020b8ff6afb0997418`.
- I ran `python -B aperture_card.py /tmp/apcard-m67.fits examples/m67.csv --format json --pixels > /tmp/fad-delta-p05/m67-ledger.json` and `python -B aperture_card.py examples/wfpc2.fits examples/wfpc2.csv --hdu 1 --format json --pixels > /tmp/fad-delta-p05/wf-ledger.json`. All source fields shared with the shipped evidence matched on both plates. Direct summation of individual ledger contributions agreed with reported raw flux to 9.1e-13 or better.
- I wrote an independent reference calculation that integrates each circle/pixel intersection as a vertical chord truncated by the pixel boundaries using adaptive quadrature. It reads detector values directly from FITS, selects annulus center samples, and recomputes clipping with Python's median and the normal 75th-percentile scale. It imports no project photometry code, Photutils, or SEP. From the extracted project directory, run `python -B /workspace/preflight-fad/reviews/P05-delta/oracle.py` after generating the two ledgers above. The reference script SHA-256 is `8a48613dbe5b7076e5d0932407655e1f1ad41697c41b903f60b656d24b203117`.

| Actual position | Independent sky median | Retained samples | Independent net flux | Absolute difference from CLI |
|---|---:|---:|---:|---:|
| M67-A | 3800 | 216 | 221790.65465891 | 0 |
| M67-B | 3688 | 344 | 211579.33791238 | 0 |
| M67-C | 3800 | 359 | 196722.15947904 | 2.91e-11 |
| WFPC2 patch-at-x28 | 313 | 76 | −2.80333708 | 9.09e-13 |
| WFPC2 edge-at-x1 | 313 | 44 | 3.05980633 | 0 |

The package reports clipped sky for all three M67 positions and both aperture/sky edge flags for the second WFPC2 position. I also created three separate integer FITS frames with a central BLANK and constant sky. For BLANK=32767 with BZERO=32768, BLANK=0, and BLANK=−9999 it excluded exactly one square pixel, kept the expected sky, and recovered net flux within 1.2e-10 of zero.

Photutils documents the distinction between geometric fractional weighting and center inclusion. SEP provides a separately implemented exact aperture sum with subpix=0. Astropy defines the Gaussian-consistent MAD scale whose inverse-normal derivation I used independently. These references support the numerical conventions tested here. The photographic plate test checks measured pixel intensity without establishing physical flux calibration. [Photutils aperture guide](https://docs.astropy.org/projects/photutils/en/stable/user_guide/aperture.html) · [SEP aperture guide](https://sep.readthedocs.io/en/stable/apertures.html) · [Astropy MAD estimator](https://docs.astropy.org/en/stable/api/astropy.stats.mad_std.html)

## Low — malformed CSV can look successful or mimic missing photometry

1. Create a file with header `id,x,y`, then the unterminated record `star,12,"12` at EOF. Run `python -B aperture_card.py examples/wfpc2.fits /tmp/fad-delta-p05/unterminated.csv --hdu 1`. It prints a valid-looking flux of 0.8305925 and exits 0. This silently accepts a truncated field. Use strict CSV parsing and return the documented invalid-input exit 2 with line context.
2. Use `id,x,y` followed by a row containing a 140000-character ID and valid coordinates. The same command exits 1 with a traceback ending `_csv.Error: field larger than field limit (131072)`. Exit 1 is reserved for a completed measurement batch with missing flux. Handle csv.Error while reading the catalog, with the same path/row diagnostic as other invalid input. The existing science checks can be retained.

Further scientific depth would come from an observational repeatability check on repeated calibrated exposures of the same field and comparison-star flux ratios. This review establishes numerical agreement on independent detector images, including partial coverage, without testing night-to-night performance.
