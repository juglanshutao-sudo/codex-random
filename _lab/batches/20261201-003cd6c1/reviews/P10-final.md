# P10 · Knot Reliquary · V3 independent final review

Reviewer `/root/review_visual`, 2026-12-02 UTC. Candidate `c1de7a40f0b1ac47c85760c0ac4e6964db7dfd0c`. The original printed continuation failure is in [P10-visual.md](P10-visual.md). I opened the new dense folios and monochrome plate and rebuilt them from isolated source.

```sh
python -B check.py
python -B verify_export.py
python -B verify_print.py
python -B press.py replay examples/orchid/recipe.json --pdf --out fresh
python -B press.py make --tiles dense.tiles --out dense
```

For the six-row all-X field I matched visits 1, 91 and 181 in the independent CSV data to the corresponding numbered crossing labels in the actual SVG. I measured the printed vector arrow's direction against the line from its tip to that label. The alignment cosine was 0.9997 on all three pages. The local start ports were 1/1/N, 6/16/S and 1/31/N, with the respective first crossing +1, +176 and +31. Folio 2 now points at 176 near the bottom of the diagram. Folio 3 points at 31 near the top center and displays only its twelve remaining crossing labels. Reading the continuation no longer requires returning to the first page. The inspected continuation PNG hashes were f187737f51647ba0a509f50dfa40e9090ab87d4cecb18fd49d6886419e19a2b6 and 8669748004f2bceba6eb712434d67b888ee80ff81c7423bbb22233b33f2b6326.

All 2,403 topology cases passed, as did malformed and existing-destination handling, no-crossing fields and multi-page export. I retraced all four orchid strands independently from their tile recipe and checked all 44 CSV visits and signed page sequences. Every regenerated non-PDF file matched the supplied sample byte for byte. All five pages of the main A4 folio and the one-page A4 monochrome plate raster-matched their supplied PDFs at 100 dpi, with zero raster objects in either PDF.

I opened the real monochrome plate. The black upper lines remain continuous where the underpass breaks, and the moth is visible without the full-page colored ground. A 150 dpi PyMuPDF grayscale render gave 4.64% mean page darkness. The provided higher-resolution check gave 4.68%, versus 49.47% for the color plate. Its pixel tests found 44 side gaps at orchid’s 22 crossings and 384 at the dense plate’s 192 crossings. The ink preview SHA-256 was fb527a835e6b82e2c2e39518209a4b88aa4066f31345e067c080dfddf2a61824.

The V1 continuation defect is resolved and the monochrome vector output passes. The darkness estimate describes image pixels. Actual ink consumption and line legibility on a particular printer remain unmeasured.
