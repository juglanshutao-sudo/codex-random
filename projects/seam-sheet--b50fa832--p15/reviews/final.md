# SeamSheet independent final review

**Pass with one low-severity print-legibility finding.** Both shipped and freshly generated missing-page PDFs now expose the missing-tile marker to Poppler. The V3 CLI retained successive manual choices and produced the expected final sheet. Poppler 26.05 printed several marker letters touching. Poppler 25.03 printed the same words clearly.

Reviewer task `/root/file_release` · Project `20261201-b50fa832-P15` · Reviewed source `ae4e06cddb776710924cc88531f8f09b9e7ee8da`. Runs on 2026-12-02 between 02:08 and 02:12 UTC used Linux x86_64, CPython 3.12.14, PyMuPDF 1.26.6, NumPy 2.3.5 and SciPy 1.17.0.

| Check | Decision and observed output |
|---|---|
| Full suite | Pass. `python -B -m unittest discover -s tests -v` ran 10 tests in 6.585 s, all passed. The reconstruction test measured 100.25 mm on the 100 mm bar. The band print measured 100.00 mm between the snap centres. |
| V1 disappeared-font regression | Pass. Poppler `pdftotext` 25.03 extracted exactly one `MISSING TILE` with empty stderr from both the published hole PDF and a fresh CLI export. Both had SHA-256 `13bef3c004d4f8f98ee01f24daed2fa515ed5b72ec400d258db941f2fba11eb9`. A 72 dpi interior crop from Poppler 26.05 had 779 dark pixels on the tinted field. I opened the actual raster and confirmed the marker was visible. |
| V3 three-tile CLI choices | Pass. Invocations of `seamsheet.py` on `examples/band.pdf` had six, two and one near-best arrangements. I supplied the generated `anchor-r1-c1-p2.json` and then `anchor-r1-c2-p3.json`. Exits were 3, 3 and 0. The first two produced reports only. The last produced a 160 × 50 mm PDF, kept both observations, and Poppler extracted “STUD   FOLD   SOCKET”. |
| New four-way tie | Pass. I made four 60 × 45 mm vector pages with three horizontal and three vertical matching rule lines and central letters C, A, D, B in source order. A 2 × 2 grid with a 10 mm overlap on both axes admitted 24 tied orders. Three generated locks reduced the near-best count to six, two and one. The final grid was `[[2,4],[1,3]]`, containing A/B above C/D on a 110 × 80 mm sheet. Input PDF SHA-256 `3136ade6fa00a80a25019f04f72b68da3b236f9e11fde3626fb7ccce29369bf2`. |

## Remaining finding

**Low severity, marker letterforms collide in the default Poppler 26.05 renderer.** I opened crops from two Poppler builds of the same PDF. In 26.05 the letters I/S, I/N and I/L touched. In the system 25.03 build all glyphs were distinct. Independent Tesseract 5.5.0 single-line recognition read the former crop as `MISSNG TLE` and the latter as `MISSING TILE`. The marker remains extractable. The printed appearance varies by renderer and may be harder to read. The current dark-pixel threshold detects an absent label but accepts touching letters. The page declares the standard Helvetica-Bold font without embedding it. Consider a subset-embedded, redistributable font for the overlay and compare the printed marker on both rendering builds.

Run from the source snapshot in a fresh output directory. The independent anchor and portable-export harness was `/tmp/file-release-20261202/P15b/probe.py`.

```sh
python -B seamsheet.py examples/missing.pdf examples/geometry.json hole --accept-holes
pdftotext hole/assembled.pdf -
pdftoppm -r 254 -png -singlefile -x 2744 -y 4220 -W 680 -H 165 hole/assembled.pdf label-default
/usr/bin/pdftoppm -r 254 -png -singlefile -x 2744 -y 4220 -W 680 -H 165 hole/assembled.pdf label-system
tesseract label-default.png stdout -l eng --psm 7
tesseract label-system.png stdout -l eng --psm 7
```

Default crop SHA-256 `9c99876f554da36f62ec38c4c63112821a7e9b2f2a91f64ebd2ddb6bd0cb9b52`. System crop SHA-256 `37e1fdbdeb0ac985ca88ad7e4ec28dcadc90698a37ac377222b73d13e0478d5a`. Measurements concern digital PDF geometry and rendering. Physical print scale and sewn fit require a printer and pattern trial.

