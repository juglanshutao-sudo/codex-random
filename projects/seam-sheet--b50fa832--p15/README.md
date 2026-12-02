# SeamSheet · 拼回版纸

Recover the order of loose sewing-pattern pages from duplicated ink in their overlaps. Supply the grid dimensions, physical overlap and tile page numbers. SeamSheet tries every placement on grids up to 3 × 3, records competing layouts and can export a full-scale PDF. A missing page stays visible in the output.

[Open the recovered organiser](examples/full/assembled.pdf) · [See the missing-centre result](examples/hole/assembled.pdf) · [Inspect the seam report](examples/hole/report.json)

![Recovered workroom wall organiser showing pocket placement and scale bar](evidence/full-assembled.png)

## Try the supplied pattern

Use Python 3.12 in a fresh environment. All reconstruction runs locally. From this directory:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python seamsheet.py examples/shuffled.pdf examples/geometry.json result
python seamsheet.py examples/missing.pdf examples/geometry.json inspection
python seamsheet.py examples/missing.pdf examples/geometry.json recovered --accept-holes
python -m unittest discover -s tests -v
```

The second command that processes a PDF exits with code 3. Read its report and check the location of the hole before using the third. Each run needs a new output directory. Exit 0 means an assembled PDF was written, 3 means review/confirmation is needed, and 2 means input or filesystem error.

The original fixture is a cut-and-sew wall organiser. The [master](examples/organiser-master.pdf) contains the 580 × 840 mm back-panel cutting outline, three pocket placement maps, divider stitching lines and a 100 mm calibration bar. The nine overlapping A4 tiles use 12 mm duplicated strips. In the complete shuffled file, the correct rows are `2 5 8 / 4 7 1 / 9 6 3`. In the eight-page file they are `2 5 7 / 4 – 1 / 8 6 3`. Page numbers are identities within the specific input PDF. The application never reads the master, the fixture generator or either expected layout.

To sew the complete sample, print/project at actual size and measure the 100 mm bar on the working surface. Cut two back panels and three pocket rectangles in the sizes marked. Turn each pocket top under twice by 10 mm and stitch. Turn each side and bottom under by 10 mm, align each pocket with its coloured rectangle, and edgestitch sides, bottom and marked dividers. Baste three folded webbing loops at the top marks facing inwards. Sew the back panels right sides together at 10 mm, leaving a turning gap. Turn, press and close the gap by topstitching. The finished back is 560 × 820 mm. The layout and sewing sequence are an original demonstration design, without a documented sewn trial.

## Use your own tiles

Measure the duplicated drawing width after excluding any blank printable margins. A usable overlap has the same piece of printed linework on both sides. A set of pages that simply butt together after removing whitespace provides no such evidence. Use an explicit JSON file, for example:

```json
{
  "rows": 2, "columns": 3,
  "pages": [2, 3, 4, 5, 6],
  "overlap_mm": [12, 10],
  "trim_mm": [5, 7, 5, 7]
}
```

`pages` selects distinct, one-based PDF pages. Omit it to use all pages. Rows run top to bottom and columns run left to right. The number of vacant cells equals the grid capacity minus the number of selected tiles. Overlap uses horizontal then vertical millimetres. Trim uses left, top, right, bottom and defaults to zero. A grid axis with just one cell may use zero overlap. Crop only the disposable margin. Preserve the duplicated portion of the drawing.

The stride is the trimmed tile width/height minus the corresponding overlap. Exports use the original page in native PDF points (72 per inch). The report lists the source clip and matching destination rectangle in points, using top-left origins. Disjoint regions let neighbours keep their available overlap beside a missing tile. Regions without source coverage receive a tinted patch. PDF path/text content remains native and raster inputs keep their source raster resolution. Page annotations and interactive widgets must be flattened first. Input layers and their interactive controls are outside the supported format. Confirm printed/projected scale independently.

## Read ambiguous results and record a lock

The report lists the best layout and up to four alternatives. `ambiguous-layout` means the runner-up is within 0.25 score units. `conflicting-seam` identifies adjacent strips with discordant ink. `disconnected-evidence` means supported overlaps fail to link all selected pages. The tool withholds the composite for any of these issues. A blank strip on both pages earns zero and cannot establish a connection. The table of seams lists source page identities, right/down orientation and their match values.

Inspect the source pages and their cover map, if available. Copy the emitted `locks-template.json` and fill in placements you independently know. Retain its format and context strings. One-based row and column are required. A JSON null page reserves a known vacant cell.

```json
"placements": [{"row": 1, "column": 2, "page": 5}]
```

```sh
python seamsheet.py examples/missing.pdf examples/geometry.json checked --locks my-locks.json --accept-holes
```

The SHA-256 context binds a lock file to the input bytes, page selection, trim, overlap and grid. Each applied lock is copied to the report. A lock constrains the candidate set. It cannot turn a blank or conflicting overlap into supported evidence. A plausible incorrect manual lock can still select an incorrect arrangement where repeated artwork looks identical.

### Walk through a real tie

The [cord-band fixture](examples/band.pdf) has three pages, each with two matching cut lines. Every one of the six orders earns the same score. The pattern key calls for **STUD at the left, FOLD in the centre, SOCKET at the right**. These labels are visible inside the pages. They give a sewist independent evidence for two placements.

```sh
python seamsheet.py examples/band.pdf examples/band-geometry.json band1
python seamsheet.py examples/band.pdf examples/band-geometry.json band2 --locks band1/anchor-r1-c1-p2.json
python seamsheet.py examples/band.pdf examples/band-geometry.json band3 --locks band2/anchor-r1-c2-p3.json
```

The first two runs exit 3 with six and two near-best arrangements. The third writes the 160 × 50 mm sheet with page order `2 3 1`. The 36 mm wide strip has snap centres 100 mm apart. Both observations are recorded in the final report. This fixture is an original illustration of repeated edges. Generate it with `python make_band.py /tmp/cord-band.pdf`. [Chosen band](examples/band-final/assembled.pdf) · [First decision](examples/band-review/report.json) · [Final audit](examples/band-final/report.json)

`near_layouts` counts **all** placements within the strict 0.25-unit score gap, including placements outside the five displayed grids. `suggested_anchor` identifies the cell whose possible values minimise the largest remaining group of these candidates. Ties favour the smaller sum of squared option counts, then reading order. Each suggested page or hole has an exact count and a ready-to-use lock file, carrying forward any existing locks. Consult an independent page map, piece label or other clue before choosing. The option counts describe the current margin; after locking a lower-scoring choice, the leading score and margin can both shift. Evidence checks still apply after every choice.

## How recovery works

1. Render the trimmed pages to grayscale at 2 pixels/mm. Threshold the ink and extract the four edge strips.
2. Measure the fraction of ink on each strip explained by the other within a one-pixel neighbourhood. The weaker of the two directional recalls determines the match. Strips with fewer than eight ink pixels or at least 65% ink coverage provide insufficient structure. A single informative side counts as a conflict.
3. Score a candidate by summing `2 × match − 1` across informative neighbouring pairs, with zero for uninformative pairs and holes. Exhaustively enumerate page assignments, deduplicating identical vacant cells. The largest supported grid has 362,880 possible placements.
4. Require a connected graph of supported seams (match at least 0.76), no conflicting seam and sufficient separation from the runner-up. Scores are heuristic evidence, with no statistical calibration. A unique layout can still be wrong.
5. Clip and translate native PDF content into disjoint output regions. Export an incomplete result only with explicit hole confirmation.

## Scope and validation

Equal physical page sizes, upright pages, standard PDF units, coincident origin-based CropBox and MediaBox, flat single-layer content and repeatable physical scale are assumed. Each trimmed side must measure 10–500 mm. A tiled axis requires a duplicated strip measuring at least 3 mm and under half a tile. At least two selected pages are required. Deskewing, overlap inference, nonrectangular tile footprints, free translation, layer switching and image restoration are outside the implementation. Flat raster PDFs work when their capture scale and alignment already agree. Light ink, printing noise, borders and repeated grids can remove distinguishing evidence. No accuracy claim on commercial pattern collections is made.

The supplied PDFs are programmatically generated vector fixtures. Tests additionally rasterise those pages and exercise equal-score repeated edges, stale/duplicate locks, an incorrect locked map, blank overlaps, native scale and coverage. The rendered measurement on the bundled 100 mm bar is 100.25 mm at 4 px/mm. The output dimensions are 606 × 867 mm. Reproduce the demo and feasibility experiment with:

```sh
python make_example.py /tmp/seamsheet-inputs
python evidence/v0.py
```

Install Poppler utilities (`pdftotext` and `pdftoppm`) to run the two independent rendering checks. Without them unittest reports these checks as skipped. The final suite includes ten tests.

[Current test output](evidence/v3-tests.txt) · [V1 baseline](evidence/v1-tests.txt) · [Iteration notes](ITERATIONS.md) · [Rendered incomplete sheet](evidence/hole-assembled.png)

## Related tools and demand

PDFStitcher documents ordered ranges, inserted blank cells, rotation, and independently measured trim. Reamly asks for the row/column counts and printed overlap. PatternNest's author demonstrates automatic grid and margin detection on a FreeSewing pattern with a cover and empty cells. These establish practical workflows for ordered digital tiling. SeamSheet addresses the narrower problem of recovering page identity when the page map is unavailable or the supplied pages have been shuffled. [PDFStitcher tiling](https://www.pdfstitcher.org/docs/page-tiling) · [Reamly assembly](https://reamly.org/assemble-pdf-sewing-pattern/) · [PatternNest comparison](https://madegrain.com/patternnest/guides/pdfstitcher-join-pattern-pages/)

The Fold Line describes manufacturers duplicating pattern markings around the print frame and sheets being accidentally skipped during printing. Projector Sewing describes the use of page-range controls for out-of-order pages and added blanks. These are documented user situations. Their frequency in digital archives is unknown. [The Fold Line assembly guide](https://thefoldline.com/blogs/pattern-series-get-ready-to-sew/the-sewing-pattern-tutorials-6-assembling-a-pdf-sewing-pattern) · [Projector Sewing tutorial](https://projectorsewing.com/pdf-stitcher-tutorial/)

Code and original sample material are distributed under [AGPL-3.0](LICENSE). PyMuPDF is available under AGPL-3.0 or a commercial licence. NumPy and SciPy distribute BSD-licensed code with component-specific notices in their packages. Dependencies are installed separately. [PyMuPDF licensing](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright) · [NumPy licence](https://numpy.org/doc/stable/license.html) · [SciPy project](https://scipy.org/)

The missing-page marker uses a bundled glyph subset of DejaVu Sans Bold, embedded in the exported PDF to preserve its spacing on printers with different substitute fonts. [Font license](assets/FONT-LICENSE.txt) · [Actual Poppler output](evidence/missing-label.png)
