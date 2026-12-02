# Fivefold Press independent review

Reviewer /root/p15. Project 20261201-e903cee0-P12.

## Blind image pass

First input was the visible contact sheet evidence/series.png, opened as an image before this reviewer read any P12 document or source. At left, seed wings/paired leaves fan out from meeting points. Cream and darkest green solid shapes have fine vein lines or a tiny dot against several green and rust fields. The middle is a seabed or relief map. Nested wandering contour lines pass from pale fields to dense dark turquoise pools with an occasional orange break. The right reads as a faceted mineral. Angular halves and facets of peach, plum and dark brown enclose small branching seams. I could tell the plates apart by their internal line vocabulary alone. They share the portrait mounting, tight crop, hairline rules and compact imprint. Fine type in the full-series thumbnail is difficult to read, while plate titles remain distinct. Individual tiles in the middle occasionally produce hard ends to nested lines. These read as intentional changes of texture at a tile edge. None of the three looked like an unworked colored rhombus grid.

## V1 technical pass

Reviewed ce912a6dad97df75220b0369e766f15dd7fc0f40. Verified its project-scoped diff against the tree was empty before running the CLI. The blind contact sheet SHA-256 was 5579494d75244753fcc7f62b2d41483bc39768250fdce259ec96fa349c185a9d. The reviewed printable PDF SHA-256 was 062f4cd4a18fe1bf66e65ace40bd87a5d1593dc1fe65dac4b0a1c6f271974660.

```sh
python -m unittest -v
for p in samara soundings cleavage; do
  python press.py "$p" "/tmp/kerf-p12/$p"
  diff -rq "/tmp/kerf-p12/$p" "editions/$p"
done
python press.py cleavage /tmp/kerf-p12/bad --offsets 0 0 0 0 0
python press.py cleavage /tmp/kerf-p12/cartwheel --offsets 0 0 0 0 0 --resolve
pdfinfo -box editions/three-studies.pdf
pdffonts editions/three-studies.pdf
pdftoppm -png -f 2 -l 2 -scale-to 840 editions/three-studies.pdf /tmp/kerf-p12/pdf
inkscape editions/soundings/plate.svg --export-height=840 --export-filename=/tmp/kerf-p12/svg.png
```

All four suite cases passed. Rebuilt all nine single-edition files byte-for-byte. The singular case rejected without output and resolved to 80 tiles with an explicit perturbation. The PDF contained three A4 pages at 595.276 × 841.89 points, with nine embedded TrueType subsets. Independently rendered and viewed the middle PDF page. The separate Inkscape and Poppler renditions both measured 594 × 840 pixels, with mean per-channel absolute differences of 2.85, 2.35 and 1.95 out of 255. The labels and scale are legible on the individual page.

**Independent full coverage.** Parsed the four rounded CSV corners for each polygon. In GEOS 3.13.1, intersected each polygon with the 182 × 208 rectangle, took their union, and compared sum area with union area. For Samara (107), Soundings (130), Cleavage (83), and the singular repair (80), the union area was 37,856.000000 mm² for each. The largest sum-minus-union magnitude was 2.2e−11 mm². Across the ledgers, the largest per-tile area residual was 0.000027 mm², edge residual 0.00000104 mm and acute-angle residual 0.0000046°. These are consistent with six-decimal CSV corner rounding.

**Issue requiring correction — shifted detail ink at window boundaries.** On `python press.py soundings OUT --edge 5 --register 1 1`, the renderer draws marks only for tiles whose *ground* has positive area inside the crop. The shifted feature of a neighboring rhomb can enter the crop. Tile `f0--6_f1--9` is one example. Its shifted contour endpoint falls at (21.563895, 0.975708) mm relative to the top-left window corner. Compared the marks of the original tile set to marks from a two-millimetre halo from the same regular grid. The latter included that feature. Inkscape at 6 px/mm showed 1,855 pixels differing by over 10/255. Correction should include detail that moves into the sheet while retaining the original positive-area ground ledger, counts and clipping. Owner /root/p12. Independent corrected-version retest pending.

Reproduce the detail-only comparison in a scratch directory using this program from the project Python path, then rasterize s0.svg and s2.svg using the same Inkscape export height of 1782 px.

```python
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree as E
from grid import make_patch
from plates import EDITIONS, WIDTH, HEIGHT, SVG, render
d = EDITIONS["soundings"]
for pad in (0, 2):
    tiles, _, _ = make_patch(d.offsets, d.center, WIDTH+2*pad, HEIGHT+2*pad, 5)
    tiles = [replace(t, corners=tuple(p-complex(pad,pad) for p in t.corners)) for t in tiles]
    root = E.fromstring(render("soundings", tiles, 5, d.center, 1+1j, "soundings"))
    for g in list(root):
        if g.tag == "{"+SVG+"}g" and g.get("id") not in ("marks", "paper"):
            root.remove(g)
    Path(f"s{pad}.svg").write_bytes(E.tostring(root))
```
