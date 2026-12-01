# Aperture Card

Measure the local-sky-subtracted flux of supplied star positions in a calibrated 2-D FITS image. Every result includes the observed aperture sum, its usable area, the estimated sky per pixel, the background subtraction and the residual flux. The optional pixel ledger lets you reproduce a measurement from individual detector values.

## Run the included observation

Use Python 3.11+ with NumPy, Astropy and Photutils. Install once in a virtual environment. Subsequent measurements need no network.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python aperture_card.py examples/wfpc2.fits examples/wfpc2.csv --hdu 1
```

The two supplied detector positions in the WFPC2 exposure demonstrate a background-dominated patch and an image edge. A negative flux is a valid noisy measurement. The second aperture loses about 2.80 of its nominal 19.63 square pixels beyond the image.

| Position | Raw sum | Usable area | Sky/pixel | Background | Net flux |
| --- | ---: | ---: | ---: | ---: | ---: |
| patch-at-x28 | 6142.937 | 19.63495 | 313 | 6145.741 | −2.803337 |
| edge-at-x1 | 5273.779 | 16.83936 | 313 | 5270.719 | 3.059806 |

## Measure a target list

```csv
id,x,y,radius,sky_inner,sky_outer
variable,125.4,91.8,4,8,12
comparison,162.1,80.2,4,10,15
```

```sh
python aperture_card.py science.fits targets.csv --hdu 1 --mask-hdu 3 --format json --pixels > measurement.json
python aperture_card.py science.fits targets.csv --hdu 1 --format csv > measurements.csv
```

Only three CSV columns are required, `id,x,y`. Optional radius columns override command defaults (3, 5 and 8 pixels). Output positions and pixel-ledger entries always use zero-based pixel centers with x indexing columns and y indexing rows. Use `--origin 1` for FITS-style one-based image coordinates. Specify HDUs by zero-based index. A mask HDU must have the same shape, with zero marking a usable pixel. Nonfinite values are also excluded. Astropy handles FITS scaling and integer BLANK before measurement.

## Read a card

1. Each source pixel contributes its intensity times its fractional circle/pixel overlap. The image intersection uses Photutils' exact circular overlap. The aperture area in JSON reconciles as usable + masked + off-image, up to floating-point rounding.
2. Sky samples are finite, unmasked pixels whose **centers** lie at or outside the inner radius and strictly inside the outer radius. Iterative clipping uses the median and Gaussian-consistent MAD (defaults of 3 sigma and 5 passes). A zero MAD keeps values equal to the median. Use `--iterations 0` for an unclipped median. Geometric ring area and counts of sampled centers have separate fields.
3. Background equals median sky × usable source area. Net flux equals observed weighted sum minus background. Flux represents only the observed fraction and is reported in the input image's integrated pixel units. Surface-brightness images need a separate pixel solid-angle conversion.
4. `APERTURE_EDGE`, `APERTURE_MASKED`, `SKY_EDGE` and `SKY_MASKED` identify partial coverage. `SKY_CLIPPED` reports rejected samples. `HIGH_SKY_REJECTION` marks removal of more than 25% of the valid sky samples. A missing raw sum or fewer than `--min-sky` retained sky samples (default 8) yields a null net flux.
5. The text view fits a quick check. CSV gives a compact spreadsheet. JSON includes complete areas, sky counts, parameters, HDU and units. With `--pixels`, each source or sky sample has coordinates, value and use status. Sum the non-null `raw_contribution` values to reproduce the raw sum. The sky fields cover pixels that participate in both the aperture boundary and an immediately adjacent sky ring.

Exit 0 means every source produced a measurement, including flagged partial measurements. Exit 1 means at least one source has a null flux. Exit 2 identifies invalid input or arguments. The program reads one plane into memory and bounds overlap calculations to each source's outer circle.

## Real observations and verification

The included Astropy example contains four small SCI extensions of HST/WFPC2 observation U2EQ0201T. The original package notice accompanies the unchanged FITS file. For a richer star field, the supplied M67 catalog selects three positions on photographic plate 07HH. M67-A gave raw sum 442525.237685, sky 3800, usable area 58.088048 and net plate intensity 221790.654659. Plate intensity has no physical flux or magnitude calibration here. [WFPC2 source](https://github.com/astropy/astropy/blob/main/astropy/io/fits/tests/data/test0.fits) · [Saved M67 cards](evidence/m67.json) · [Data provenance and references](docs/references.md)

```sh
python -m pip install -r requirements-verify.txt
python -B verify.py
# Optional public plate. The test checks its pinned SHA-256.
curl -fL -o M6707HH.fits https://raw.githubusercontent.com/astropy/photutils-datasets/8c97b4fa3a6c9e6ea072faeed2d49a20585658ba/data/M6707HH.fits
python -B verify.py --m67 M6707HH.fits
python aperture_card.py M6707HH.fits examples/m67.csv --format csv
```

The complete run exercised five positions across two real observations against SEP's separate exact-aperture implementation. Known injected signal, mask loss and pedestal invariance test the background accounting. Python 3.12.14, NumPy 2.3.5, Astropy 7.2.4, Photutils 2.3.0 and SEP 1.4.1 were used on Linux x86-64. [Verification results](evidence/verification.json) · [Stage record](docs/stages.md)

A foreground star filling most of the annulus, a strong sky gradient, saturation or an incorrectly centered aperture can bias the flux even when clipping keeps many samples. The sky MAD reports background variation. It is not a propagated stellar flux uncertainty. Magnitude conversion, PSF modeling, automatic detection and image calibration require separate methods.
