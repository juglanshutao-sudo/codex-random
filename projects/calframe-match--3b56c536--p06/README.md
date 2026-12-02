# Calframe Match

Calframe Match audits a directory of astrophotography light frames against a library of prebuilt darks, flats and biases. It reads FITS cards, checks a camera profile and lists the master settings needed to cover the session. Each finding links a science frame to a master filename and the metadata behind the decision.

In the included two-night session, one of three lights has complete coverage. Both blue lights need the same 120-second dark and the same B flat. The existing dark is 6 °C warmer than the lights, beyond the 1 °C limit. The B flat has no Y-binning card. Checking that card against an acquisition log could save a new flat exposure. [Sample report](evidence/gaps.txt)

## Run the example

Use Python 3.12 and a terminal in this directory. The auditor and tests use the standard library. The tested interpreter was CPython 3.12.14 on Linux.

```sh
python -B calframe.py --lights sample/lights --masters sample/masters/common --masters sample/masters/gaps --profile sample/profile.json
```

An exit status of **1** is expected for that example. To see the session after replacing the two problem masters, run

```sh
python -B calframe.py --lights sample/lights --masters sample/masters/common --masters sample/masters/repaired --profile sample/profile.json
```

All three lights are covered and the command exits **0**. Add `--masters sample/masters/tie` to the repaired command for an equally good second dark. Add `--format json` to either command for all candidate tests, per-card input evidence, the normalized policy, unresolved light metadata and grouped needs. Standard output can be redirected to a new report file. Exit **2** indicates invalid arguments, unavailable directories or a malformed profile. Files with bad headers appear in the report and produce exit **1**, even if all classified lights are covered. [Repaired report](evidence/repaired.txt) · [Tie report](evidence/ties.txt) · [Machine-readable gap report](evidence/gaps.json)

## Audit an observing session

1. Copy the example profile and edit its header aliases, native units, master labels, filter spellings, unknown-value sentinels and tolerances. Select the master types required by your reduction recipe. The included profile demonstrates all three. A master dark may already include bias, so the scientific workflow determines whether a separate bias is appropriate.
2. Point `--lights` at the science frames and repeat `--masters` for each master library. The scanner descends into subdirectories. It reads uncompressed `.fits`, `.fit` and `.fts`, case-insensitively. It treats the type card as evidence. Configure a camera that stores raw and master darks with the same type label only when the input library has been independently identified as prebuilt masters.
3. Read **UNCOVERED MASTER TARGETS** in descending number of affected lights. Each line groups matching nominal settings. For an unknown master, verify the listed header or obtain a replacement. Unknown light facts go to a separate inspection list because the desired settings are still unconfirmed. Equally good master paths are listed together.

## Matching method

| Type | Required equality | Tolerances |
|---|---|---|
| All masters | Detector identifier, primary array width and height, X/Y binning, gain and offset | None |
| Dark | All shared constraints | Inclusive limits on absolute exposure and detector-temperature differences |
| Flat | All shared constraints, canonical filter and optical train | None |
| Bias | All shared constraints | None |

A quoted FITS string may contain a slash or doubled quote. Multiple alias cards must agree after normalization. Numeric cards accept FITS decimal or exponential syntax, including D exponents. Exposure supports s/ms/us and temperature supports C/K. An explicit suffix overrides the alias's native unit. Filter and type aliases match case-insensitively through the declared dictionary. Detector and optical train labels preserve case. Whitespace around labels is ignored. Unmapped labels, sentinels, absent facts, invalid values and disagreements remain visible under the input's `facts` and `observations`. One known mismatch rejects a candidate even when a second constraint is unknown. An unknown fact without a known mismatch leaves the candidate open for inspection.

For compatible darks, the score sums absolute differences divided by their respective tolerances. A zero tolerance requires equality and contributes zero. Flat and bias matches score zero. The least score wins and exact rational score ties remain visible. A tie counts toward coverage and preserves the operator's choice. Candidate evaluations use only the fields that apply to their type.

The shopping list contains one target per distinct uncovered nominal tuple and master type. Two nights with identical settings share one row. Nearby dark settings with overlapping tolerance intervals can still form separate rows. Acquisition counts assume the desired nominal values can be set on the camera. Runtime is proportional to the number of evaluated light/master pairs, and the JSON retains that many candidate records.

## Evidence and reproduction

```sh
python -B tests/verify.py
python -B tools/probe.py
python -B tools/make_sample.py /tmp/calframe-example
```

All 11 sample images are original, deterministic synthetic primary HDUs. Each has a 48 × 32 signed 16-bit pixel array, a patterned bias floor and seeded read noise. Light images include three star-like profiles, darks contain two hot pixels and flats have radial shading. The generator records the settings, seeds, nights and simple signal model in source. The miniature arrays are illustrative and carry no quantitative camera-performance claim. Filenames omit frame settings to exercise actual header matching.

The contract tests regenerate the FITS files, compare their bytes with the archived fixtures, run the CLI through gap, repaired and tied states, and compare all input hashes before and after. Additional cases exercise conflicting aliases, inclusivity at tolerances, bad profiles, truncated input and unclassified frames. An optional independent CFITSIO pass opens every archived FITS image and decodes all 1,536 pixels. Run `python -B tools/cfitsio_oracle.py` with a system CFITSIO shared library installed. CFITSIO reported version 4.06 during verification. [Input SHA-256](evidence/input-sha256.json) · [Independent pixel readings](evidence/fits-reader.json) · [Iteration log](ITERATIONS.md)

## Scientific scope

Use this tool for standard two-dimensional primary FITS images from one configured acquisition profile. It checks the dimensions and minimum padded data length and reads header values. An operator still needs to check pixel quality, timestamps when aging matters, master provenance and whether the optical train or dust pattern changed. Enable the optional origin and readout fields for windowed detectors. Hardware changes absent from the profile can still produce identical recorded metadata. The primary reader supports conventional 8-character keys and single-card values. Multi-extension cameras, compressed FITS images, CONTINUE strings, checksums, dark scaling, debayering, registration, stacking and pixel calibration are outside this implementation.

## Workflow references

- The Astropy CCD Reduction Guide compares 70.011-second and 70.0-second exposures and accepts the difference for its worked data. Calframe Match makes each camera profile state its own exposure limit and records the measured difference. [Calibrate dark images](https://www.astropy.org/ccd-reduction-and-photometry-guide/v/2.0.1/notebooks/03-05-Calibrate-dark-images.html)
- Siril documents choosing calibration inputs, temperature-dependent dark current and dark optimization. Calframe Match consumes the operator's prebuilt masters and performs the readiness check before reduction. [Siril calibration guide](https://siril.readthedocs.io/en/stable/preprocessing/calibration.html)
- ASTAP already checks exposure, temperature, filter and dimensions. It can prefer a dark by date. Its 2023 history records a shipped issue column explaining incompatibilities, evidence that this question arises in a real stacking workflow. Calframe Match exports all choices together with an acquisition list that can move between reduction tools. [ASTAP manual](https://www.hnsky.org/astap.htm) · [ASTAP history](https://www.hnsky.org/history_astap.htm)
- The ccdproc ImageFileCollection examples select subsets such as red light frames by FITS keyword. Calframe Match supplies cross-frame, type-specific checks, unknown-field handling and per-light assignments over that header-inventory task. [ImageFileCollection](https://ccdproc.readthedocs.io/en/2.5.0/api/ccdproc.ImageFileCollection.html)

References were recorded on 2026-12-01. Reference pages remain the work of their respective authors. All project code, documentation and synthetic fixtures are original and available under the [MIT license](LICENSE). The optional decoder uses the locally installed CFITSIO library. No third-party code or observational images are bundled.

## Windowed detectors and readout modes

Two captures can share width, height, binning and exposure but sample different parts of a sensor. Enable paired `roi_x` and `roi_y` aliases and optionally a `readout_mode` alias in a camera profile. The origins are nonnegative integer coordinates in the camera's declared convention; values from different camera conventions require separate profiles. An absent origin is reported as unknown. Existing profiles retain their original policy.

```sh
python -B tools/windowed_demo.py /tmp/new-windowed-session
python -B calframe.py --lights /tmp/new-windowed-session/lights --masters /tmp/new-windowed-session/masters --profile examples/windowed-profile.json --format json
```

With the example legacy profile all four equal-size darks tie. With the strict profile one dark matches, one is shifted, one uses fast readout, and one lacks an origin. [Observed fit and rejections](evidence/windowed.json)
