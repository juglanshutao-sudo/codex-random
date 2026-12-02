# Axis Cabinet

Inspect the variation metadata in a variable font before release. List its localized axis names and named styles, reproduce a designer's coordinates, and audit invalid records in a build script. The included Noto Sans Armenian release has a nonlinear weight axis. Setting weight to 250 gives a linear normalized value of −0.5 and an avar-mapped value of −0.6484375. [Fixture and license](fixtures/README.md)

## Inspect a release candidate

Use Python 3.10 or newer from this directory. The CLI uses the standard library and reads the input file without modifying it.

```sh
python axis_cabinet.py inspect fixtures/NotoSansArmenian-VF.ttf
python axis_cabinet.py map fixtures/NotoSansArmenian-VF.ttf wght=250 wdth=85
python axis_cabinet.py map fixtures/NotoSansArmenian-VF.ttf wdth=85 --instance 6 --json
python axis_cabinet.py audit fixtures/NotoSansArmenian-VF.ttf --strict --json
```

1. **Inspect** lists min/default/max, hidden axes, avar breakpoints and zero-based named instance indices. Use `--lang fr-CA` to prefer a locale in text output. Selection falls back to the same language, English, then an available record. JSON exposes all readable localized records for the referenced IDs.
2. **Map** starts at the axis defaults or at the named record selected by `--instance`. Supply axis overrides as `TAG=VALUE`. The output shows requested and clamped design values, default normalization, and piecewise avar interpolation. Values are continuous coordinates, before any rasterizer-specific rounding. For this font the width default equals the maximum. Requesting 120 clamps to 100 and maps to zero.
3. **Audit** returns exit 0 for a clean check or warnings alone, 1 for errors or warnings under `--strict`, and 2 for unusable input. JSON findings include severity, code, location and detail. Structural errors produce a diagnostic on stderr. `inspect` also lists findings. A map with invalid breakpoints or an inconsistent axis range is refused.

[Example inspection](examples/inspect.txt) · [Custom location JSON](examples/location.json) · [Release workflow and prior work](docs/references.md)

## Compare two releases

```sh
python axis_cabinet.py compare fixtures/2.005/NotoSansArmenian-VF.ttf fixtures/NotoSansArmenian-VF.ttf
```

Noto Sans Armenian 2.005 exposed 36 named locations. Version 2.008 exposes nine. The 27 removed menu entries are the nine weights at each of widths 62.5, 75 and 87.5. Both versions still accept those width coordinates and have identical normalization functions.

For each shared axis, `compare` evaluates the union of both releases' min/default/max and avar knots in design units. It reports the greatest absolute change in the continuous normalized coordinate and a design value where that change occurs. Between consecutive knots the difference is linear, and outside the combined bounds both mappings are constant. When the releases have the same axis tags, it also compares the explicit named records by exact design coordinates and preferred localized labels. Label comparisons use one selected language, configurable with `--lang`. When axis sets differ, the report lists the added/removed axes and compares the shared curves. Use `--json` for structured results. A successful comparison returns exit 0 even when it finds release changes.

[Full comparison](examples/releases.txt) · [Validation against independent FontTools reads](evidence/release-oracle.json)

## Scope

Stand-alone sfnt files with TrueType or OTTO signatures, fvar 1.0, optional avar 1.0, and name versions 0 and 1. Supported strings include Unicode and Windows UTF-16BE records, Windows GBK/Big5/CP949, and English Macintosh Roman. Other codecs produce warnings. Numeric language IDs survive alongside resolved locale tags. The audit covers axis tag syntax and range order, duplicate tags, reserved flags, name references and IDs, instance coordinates and repeated records/labels, and avar monotonicity, range and required anchors. A missing named record for the default location is valid.

TTC, WOFF, WOFF2 and avar 2.0 need a different reader. Checksums, glyph interpolation, STAT consistency and the correctness of translations are outside this audit. The two included releases are production TTFs. OTTO table framing is exercised by synthetic test inputs.

## Verify

```sh
python -m unittest discover -s tests -v
python -m pip install 'fonttools==4.61.1'  # only for the optional verification tools
python tools/probe.py
python tools/oracle.py
python tools/release_oracle.py
```

The oracle verifies the fixture hash, axis triples, named coordinates, localized names and all segment breakpoints. It compares 2,205 locations spanning boundaries, interiors, anchors and clamped values with FontTools. The maximum absolute coordinate difference was zero for this fixture. [Oracle evidence](evidence/fonttools.json) · [V0 risk probe](docs/iterations/v0.md) · [V1 verification](docs/iterations/v1.md)

[Review-driven tag repair](docs/iterations/v2.md) · [Historical release comparison](docs/iterations/v3.md)
