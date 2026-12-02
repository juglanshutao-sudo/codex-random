# Iterations

## V0 · Core feasibility

Owner `/root/p09` ran `python checks/v0.py` under CPython 3.12.14 before implementing the parser. The prototype integrated a 100 cd source in six uneven angular bands, including zones crossing the horizon. The criterion was absolute error below 10⁻⁹ lm against 4πI. The sum was 1256.6370614359173 lm with zero difference at double precision. This established the ring-area weighting. The probe has no IES parsing, angular reconstruction or measured input. [Raw bands and oracle](../evidence/v0.json)

## V1 · Complete Type C ledger

The owner implemented edition-aware parsing, azimuth-weighted integration over nonuniform angular spacing, angular symmetry, exact integration of the piecewise-linear vertical model, partial hemisphere handling and atomic JSON or text output. The new gallery pendant supports an offline end-to-end demo. The two validation methods challenge distinct errors: a nonconstant analytic first moment detects vertical weighting errors, and the measured-file checker re-reads the fixture independently and samples a full azimuth grid instead of collapsing planes.

Executed on Linux with CPython 3.12.14:

```sh
python -m unittest discover -s tests -v
python lumen_rake.py examples/gallery-pendant.ies --zones 0,30,60,90,120,150,180 --format json -o evidence/gallery-ledger.json
python lumen_rake.py /tmp/examp1.ies --zones 0,30,60,90,120,150,180 --format json -o evidence/ledalite-ledger.json
python checks/compare_measured.py /tmp/examp1.ies
```

Nine tests passed, covering the four symmetry classes, a rotated half, an open periodic seam, cropped hemispheres, absolute zero, malformed and unsupported inputs, and preserving an existing output through an error and retry. The measured ledger produced 5296.654924173437 lm. Three midpoint grids produced maximum single-band discrepancies of 0.17454, 0.00675 and 0.00169 lm. [Test output](../evidence/v1-tests.txt) · [Comparison by band](../evidence/ledalite-comparison.json)

The V1 snapshot is ready for independent review. Remaining review targets include behavior on additional manufacturer files, common unsupported photometry variants, and how clearly the command reports assumptions.

## V2 · Measurement coverage and diagnostics

The reviewer supplied a 2019 file with 0°, 90°, 183° planes and inconsistent readings at both poles. The CLI had silently interpolated most of a half-circle. The regression reproduced that behavior. Azimuth coverage and seam width now travel with each ledger, 2019 open webs require explicit confirmation via the CLI option, and pole intensity ranges are recorded and checked. Validation retained the legacy 2002 compatibility case and the measured 1995 fixture. Original source values and the integrated Ledalite result remain intact.

## V3 · Invert the emitted flux curve

The original zones answered how much light enters a specified cone. The new inverse query finds which half-angle encloses a given share, using the same solid-angle integral and interval bisection. Tests compare three percentiles with the analytic isotropic sphere, while the measured sample shows its median-emission half-angle lies above the horizon. Eleven tests passed. The solver describes the supplied angular grid and interpolation model; it cannot recover an unmeasured narrow lobe.
