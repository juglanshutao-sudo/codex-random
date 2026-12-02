# Stage record

## V0 · Check the uncertain junction

`python evidence/v0.py` reproduces the axis-aligned experiment in [v0.txt](../evidence/v0.txt). The T block allows only x=2 at the root. On its right side y=2 becomes legal. All four candidate interior grid lines cut a patch in the five-patch spiral. This initial experiment used rectangles and assumed a valid tiling.

## V1 · End-to-end decision and replay

The validated convex-integer input now covers slanted and segmented seams. The project includes the planner, bottom-up plan replay, independent obstruction verification, and numbered SVGs. The README commands regenerate both full examples. Signal Flags verifies four joins. Framed Pinwheel identifies five trapped pieces, excluding its attachable border. Five test groups cover single pieces, winding and collinearity, external geometry and partition errors, altered certificates, duplicate JSON keys and the CLI. Printable sheets currently auto-fit the drawing in finished-face orientation. A paper-side view at declared physical size remains a concrete reference gap.

## V2 · Paginate the 64-patch boundary case

The [independent V1 review](../reviews/ordinary.md) found that the 64-strip diagram occupied a single 936.52 mm sheet and that narrow patches crowded the labels. Rebuilt the index on A4 pages with separate position cards whenever in-piece labels cannot fit or seams are dense. The SVG entry also produces a complete HTML packet for multi-page jobs. Direct PDF export uses Inkscape and pdfunite.

Reproduced the reviewer's square 64-strip fixture using `python evidence/strips.py > strips.json`, `python seamorder.py plan strips.json --sheet strips-a4.pdf > strips.plan.json` and `python seamorder.py replay strips.json strips.plan.json`. The proof verified 63 joins. `pdfinfo strips-a4.pdf` reported eight pages, each 595.276 × 841.89 points. `pdftotext -layout strips-a4.pdf` recovered joins 1–63 once each and 64 patch locator headings. Raster inspection of the print output checked the first, final join and final locator cards. The complete [rendered PDF](../evidence/strips-a4.pdf) is included. The diagrams remain finished-face references and are scaled to fit.

## V3 · Choose a shorter assembly tree

Added `--order min-depth`, a height-bounded exact search, and depth reporting in replay. The large strip example changed from depth 63 to depth 6 while using the same 63 joins. For a real external layout, the seven-piece public-domain Tangram needs at least four rounds despite a leaf-count lower bound of three. Its [replayable plan](../evidence/tangram.plan.json) checks all six seams. The [source transformation](design.md#external-geometry) identifies the exact SVG version.

`python evidence/depth_oracle.py` independently checks all 322 rectangle tilings of the 3×3 grid. Two were blocked. In 34 tilings the new planner improved the first solution, and 140 feasible tilings needed more rounds than the leaf-count lower bound. [Raw summary](../evidence/depth-oracle.txt). Six automated test groups passed, including the earlier positive/negative replay and new pagination and optimization probes.
