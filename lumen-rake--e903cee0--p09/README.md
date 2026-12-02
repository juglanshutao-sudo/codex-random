# Lumen Rake

How much light leaves a fixture above the horizon? Lumen Rake integrates the candela measurements in a Type C IES file and reports lumens and percent of total fixture output by angle. On the Ledalite 251602SN-12EO sample, 3,665.84 of 5,296.65 lm go into the upper hemisphere, or 69.21%. The synthetic gallery pendant below sends 27.63% upward.

## Run a fixture

Use Python 3.10 or later. All runtime code uses the standard library.

```sh
python lumen_rake.py examples/gallery-pendant.ies --zones 0,30,60,90,120,150,180
python lumen_rake.py examples/gallery-pendant.ies --zones 0,90,180 --format json -o /tmp/pendant.json
python -m json.tool /tmp/pendant.json
```

Angles are degrees from nadir (straight down). Ninety degrees is horizontal and 180° is straight up. Enter comma-separated, strictly increasing boundaries covering 0 through 180. The default is eighteen 10° zones. Each row gives a disjoint band's solid angle, flux and percentage of total luminaire output. A zero-flux distribution has undefined percentages, displayed as a dash or JSON null.

| Gallery pendant band | Flux | Share of fixture |
| --- | ---: | ---: |
| 0–30° | 86.177 lm | 20.24% |
| 30–60° | 143.806 lm | 33.77% |
| 60–90° | 78.197 lm | 18.36% |
| 90–120° | 38.827 lm | 9.12% |
| 120–150° | 53.864 lm | 12.65% |
| 150–180° | 24.966 lm | 5.86% |

The JSON ledger includes the source filename and SHA-256, fixture identifiers, photometric edition, absolute or relative measurement, angular grids, symmetry, individual scale factors, and each result before display rounding. Rated lamp lumens remain metadata. The intensity table supplies the luminous output. [Example ledger](evidence/gallery-ledger.json)

## How the integration works

At polar angle θ and azimuth φ the flux element is I(θ,φ) sin(θ) dθ dφ in radians. Lumen Rake assumes candela varies linearly between adjacent measured angles along each axis. It integrates each azimuth span by its actual width, averaging its two measured endpoints. Mirror symmetry lets the mean over a measured quarter or half represent all azimuths. The vertical step clips these measured intervals to the requested bands, then integrates linear intensity against sin(θ) in closed form.

| Horizontal input | Interpretation |
| --- | --- |
| Single 0° plane | Axisymmetric |
| 0–90° | Four mirrored quadrants |
| 0–180° or 90–270° | Two mirrored halves |
| 0–360° | Full web. Both endpoints contribute to adjacent intervals. A mismatch is reported. |
| 0° to an angle strictly between 180° and 360° | Legacy full web. Join the final plane linearly to the first at 360° and report that assumption. |

Accepted edition tags are IESNA91, IESNA95, IESNA:LM-63-1995, IESNA:LM-63-2002 and IES:LM-63-2019. All applied factors appear in the ledger. Candela and ballast factors multiply every sample. The second ballast field is also applied for 1991. Vertical coverage can be 0–180°, 0–90° or 90–180°. A missing hemisphere contributes zero. The CLI records this assumption and marks nonzero intensity at a cropped horizon for follow-up.

The input must contain Type C photometry with TILT=NONE. For an unsupported type or tilt table, use a Type C export measured or corrected for the desired orientation. For a truncated table, restore the original file from its provider. Parsing and calculation finish before a saved result is replaced. The CLI exits with code 2 on input and output errors. Try a rejected partition and recover with a complete one:

```sh
python lumen_rake.py examples/gallery-pendant.ies --zones 0,90 --format json -o /tmp/pendant.json
python lumen_rake.py examples/gallery-pendant.ies --zones 0,90,180 --format json -o /tmp/pendant.json
```

The result estimates emitted flux between measured directions. Coarse measurement spacing, particularly across narrow beams, limits accuracy. Room illumination, surface reflections, actual operating conditions and compliance ratings require additional information.

## Measured comparison and tests

The published Radiance fixture records Ledalite's two-lamp test 2100101 with 73 vertical readings in each of five C-planes. A separate checker reads that pinned file, mirrors its measurements explicitly over all 360°, and integrates six 30° zones on progressively finer midpoint grids. The finest grid (0.125° vertically, 1.25° horizontally) totals 5,296.658 lm, 0.003 lm above the ledger. The maximum single-band difference is 0.00169 lm. This checks integration of the supplied measurements. It provides no independent measurement of the physical fixture. [Raw comparison](evidence/ledalite-comparison.json) · [Measured ledger](evidence/ledalite-ledger.json)

```sh
python -m unittest discover -s tests -v
python checks/v0.py
curl -fsSL https://raw.githubusercontent.com/NREL/Radiance/2fcca99ace2f2435f32a09525ad31f2b3be3c1bc/src/cv/mgflib/examp1.ies -o /tmp/examp1.ies
python checks/compare_measured.py /tmp/examp1.ies
python lumen_rake.py /tmp/examp1.ies --zones 0,90,180
```

The checker verifies the input SHA-256 before use. The upstream project publishes the Radiance Software License v1.0. The measurement header identifies Ledalite as the manufacturer. This distribution contains the locally authored synthetic fixture and the computed ledgers. Retrieve the measured input directly from its pinned source for reproduction. [Fixture source](https://github.com/NREL/Radiance/blob/2fcca99ace2f2435f32a09525ad31f2b3be3c1bc/src/cv/mgflib/examp1.ies) · [Upstream license](https://github.com/NREL/Radiance/blob/2fcca99ace2f2435f32a09525ad31f2b3be3c1bc/License.txt)

[Project brief and workflow references](docs/brief.md) · [Iteration record](docs/iterations.md)

## Angular coverage and flux cones

The JSON ledger lists the measured horizontal span, the interpolation model and the width of the inferred seam. For open full webs from 1991, 1995 and 2002 the legacy reader joins the last C-plane to the first. For a 2019 web that lacks its closing plane, review the source before explicitly selecting `--assume-periodic`. Measurements at 0° and 180° describe one physical direction at each pole. The ledger retains the measured minima and maxima and flags disagreement between C-planes.

Add `--cones 10,50,90` to find the half-angles from nadir containing those fractions of the fixture's emitted flux. For the published Ledalite sample these were 25.9293°, 115.8587° and 153.6593°. The solver integrates the measured intensity interpolant and inverts its cumulative flux. This is a cumulative-light measure; the conventional half-peak beam angle uses an intensity threshold. A zero-output lamp has no flux cone. [Measured case](evidence/ledalite-cones.json)
