# Knot Margin

A page border you can solve with a pencil. Enter the triangle on the outer wall, wind around a rectangular leaf, and reach the circle inside the frame. Branches lead to dead ends. Exactly one route connects the two openings.

![An A5 botanical bookplate surrounded by a playable maze](evidence/folio.png)

## Make a border

Python 3.10+ and its standard library run the exporter and unit tests. Run the commands from this directory. Choose a new output directory for each edition. The exporter stages all five files together and publishes the complete directory in one operation. An existing folder is preserved.

```sh
python knot_margin.py my-leaf --page a5 --seed linden
python knot_margin.py my-card --page 170x110 --inset 6 --band 13.5 --lanes 3 --edge left --direction ccw --seed dock
python knot_margin.py --help
```

| Output | Use |
|---|---|
| `border.svg` | Place the puzzle behind text or an illustration in a page-layout editor. |
| `overlay.svg` | The transparent answer alone. Import at the page origin, with the same physical size and registration as the puzzle. |
| `proof.svg` | The two layers combined, ready for an answer page. |
| `edition.json` | The editable recipe, including physical dimensions, gate placement and seed. |
| `calibration.svg` | A trim-sized page with two perpendicular 20 mm rulers for checking print scaling. |

Choose `a5`, `a4`, `letter`, or a custom `WIDTHxHEIGHT` in millimeters. `--inset` sets the trim-to-wall distance, `--band` sets frame thickness and `--weight` sets the printed stroke width. `--lanes` controls density, `--edge` places the two gates and `--direction` sets the overall winding. A text seed and unchanged parameters repeat the edition on the same Python version.

The default A5 frame uses a physical 8 mm inset, 18 mm band, four lanes and 0.45 mm walls. Its inner rectangle measures 96 × 158 mm. Leave 4 mm of additional padding for the exit mark and for visual separation. For a smaller trim, adjust band or lane count to preserve pencil clearance. The generator rejects geometries with a conservative clear passage width under 1 mm.

## Reopen an edition

Save the JSON recipe with the artwork. Reopen it to reproduce all five files byte-for-byte under the same Python version. Edit its dimensions or seed, or override selected fields on the command line to compare variations. Keep each version in a fresh output directory.

```sh
python knot_margin.py replay --recipe samples/card/edition.json
python knot_margin.py companion --recipe samples/card/edition.json --edge right --direction cw --seed alder
```

## Place and print

Open the SVG as a full page, or import it at its native dimensions and align the **page bounds** of both SVGs. Aligning painted-object bounds can shift the answer. Place copy within the inner rectangle and print at 100% or Actual Size. Print `calibration.svg` on the same paper and printer settings. Measure between the end-tick centers on both axes. Each should span 20 mm. A desktop printer's imageable area still depends on the device. For a PDF export with Inkscape 1.x, run the following command.

```sh
inkscape my-leaf/border.svg --export-filename=my-leaf/border.pdf
```

The [A5 puzzle PDF](samples/a5/border.pdf) is ready to print. The [landscape answer](samples/card/proof.svg) shows counterclockwise winding. The [botanical specimen](samples/folio.svg) shows original vector artwork inside the frame. Rebuild that sample with `python samples/folio.py`.

## Construction

The frame is a grid of lanes wrapped around nested rectangles. Each side gets the same number of angular divisions at every depth, so neighbors meet at the diagonal corner miter. A radial wall between the two gate columns obliges the solver to visit all four sides. A seeded iterative depth-first traversal carves one edge per newly reached cell. This produces a connected tree with one solution between the gates.

The solver reconstructs the cell chain with breadth-first search. At an angular crossing its pen visits the shared face midpoint before the next cell center. At a corner this gives the extra vertex needed to keep the stroke within the corridor. Counterclockwise winding reverses the perimeter coordinate before mapping it into the same physical page.

## Verify

```sh
python -B -m unittest -v test_knot
python evidence/v0_corner.py
python evidence/raster_check.py
```

The optional raster check requires Inkscape 1.x on PATH and Pillow (`python -m pip install Pillow`). It rasterizes independent artwork and answer files at 254 DPI, checks their physical pixel dimensions, tests for ink collisions and measures both calibration rulers. The included [test transcript](evidence/tests-v3.txt), [raster check](evidence/raster-v3.txt), [design and research](evidence/design.md) and [stage history](evidence/stages.md) document the checked version. Physical paper and printer tolerances have not been measured.

Code and original illustrations are under the [MIT license](LICENSE).
