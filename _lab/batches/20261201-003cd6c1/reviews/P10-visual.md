# P10 · Knot Reliquary · independent visual and use review

## First look, before reading the implementation

I opened three images directly. The four-color plate separates closed paths around a moth, and visible breaks distinguish which ribbon passes underneath at a crossing. The strand study is usable as a tracing exercise. I can follow the heavy upper curve against the faint context and match its numbered crossing circles to entries such as +1 and −2. The small directional arrow almost touches crossing 1, and its head and the two-digit labels need enlargement on screen. The two variant thumbnails have visibly different paths, crossing positions and color distributions around the same center engraving.

| Examined image | SHA-256 |
| --- | --- |
| evidence/plate.png | 78eb28f3171ca32086287fa7e0a846a8e8c14a944d76ad0353b06ae54b37268f |
| evidence/strand.png | 1c8a046d3e5837710100df07c7eba79256b28d5f665bf38b84b989e405c5791e |
| evidence/variants.png | 5091dc04590cc4fef1d74ef1f54939d45847ec6b54e4343f8c28457a36aa1cc2 |

## Trace and print reproduction

Independent reviewer `/root/review_visual`, 2026-12-02 UTC. I ran these commands in a private copy with an empty output directory.

```sh
python -B check.py
python -B verify_export.py
python -B press.py replay examples/orchid/recipe.json --pdf --out /tmp/r003-visual/orchid
pdfinfo /tmp/r003-visual/orchid/folio.pdf
pdfimages -list /tmp/r003-visual/orchid/folio.pdf
diff -qr --exclude=folio.pdf examples/orchid /tmp/r003-visual/orchid
```

All 2,403 topology cases passed. The export suite passed malformed input, existing destination, crossing-free fields, and pagination. Across nine fields the largest measured centerline join error was 1.66 × 10⁻¹³ drawing units. All exported SVG, JSON and CSV files matched the sample byte for byte. The new PDF contains five 595.276 × 841.89 pt A4 pages and zero raster image objects. I compared every page rendered by PyMuPDF at 1.2× and obtained five pixel-identical results. The PDF file identifiers differ between bindings. The original and new PDF SHA-256 values were c66b6078179aec109e74157e309f1d3b9bcfc65ccad112b9b7407fa66f5b865a and 278407f68b320b19f85997ed97c8316c44eb876fd6857d697380d105c9b360f4.

Using a separate traversal of the exported recipe and documented N/E/S/W pairings, I followed each path until its starting port returned. The loops had 52, 52, 8 and 8 tile passages, with 18, 18, 4 and 4 crossing visits. All 44 independently traced crossing addresses and entry/exit directions matched the CSV. I also extracted the signed words from the printed SVGs. Each matched its CSV order and every number 1–22 occurred once as an overpass and once as an underpass. This includes strand 1, which begins +1, −2, +12 and finishes −22, +17, −11.

## Printed continuation points to the wrong start

A maximum-density supported field exposes a reading problem absent from the five-page sample. Generate a manual tile file of six lines, each containing 32 X characters, then run the following command.

```sh
python -B press.py make --tiles dense.tiles --out dense-atlas
```

The edition contains 192 crossings and ten sheets. Strand 01 occupies three sheets. Folio 2 prints visits 91–180 starting at +176. Folio 3 prints visits 181–192 starting at +31. Every sheet uses exactly the same dark strand, arrow and instruction “Start at ring 1, sector 1, port N. Follow the arrow.” Following it on the continuation pages takes the reader to +1, so the first crossing does not agree with the local sequence. Correct footer intervals do not identify the physical restart location. A continuation-specific arrow and entry port would let a reader resume at the top of each printed sheet. The single-folio sample traces successfully. Color on paper, actual printer scale and legibility by a human reader at print size remain unmeasured.
