# Bead Rung · 珠绳谱

Turn a lettered, outside-view bead-rope design into a sheet you can take to the stringing table. The PDF tells you what to put on the needle, one color run at a time. The companion SVG reconstructs the unrolled rope directly from that needle order.

![Tideglass reconstructed from its loading order](docs/evidence/preview-1.png)

## Make the sample

Use Python 3.10+ and ReportLab 4. Run these commands in this directory. Each output directory must be new.

```sh
python -m pip install -r requirements.txt
python bead_rung.py compile examples/tideglass.json tideglass-run
python bead_rung.py unwind tideglass-run/order.json > recovered.json
python bead_rung.py render tideglass-run/order.json regenerated-run
python -m unittest discover -s tests -v
```

The original *Tideglass* motif makes two open diamonds around a copper-colored center over the full sample. The 12-around piece takes 288 beads in 24 rounds. Pull 138 Midnight, 78 Sea glass, 52 Shell and 20 Copper beads of one size. Use your usual pre-strung bead-rope setup and test the orientation on a short swatch. Open the [stringing sheet](examples/tideglass/sheet.pdf), [full-size chart](examples/tideglass/preview.svg), [needle order](examples/tideglass/order.json) or [recovered draft](examples/tideglass/unwound.json).

**At the table.** Start with loading positions 1–12 on page 1. String 5 Midnight, 1 Sea glass, 1 Shell, 3 Sea glass, 1 Shell and 1 Sea glass. Tick that range and continue downward. Within a range, read left to right and wrap to the next line. Continue on page 2. The last bead loaded is the first worked at the free end. Every sheet row gives the destination work round for its beads.

## Draw your own chart

Copy [the source draft](examples/tideglass.json). Assign each color an uppercase letter, a printable English label and a six-digit hex swatch. Give the pattern a printable ASCII title. Every string in `rows` is one round read from column 1 toward increasing columns, as viewed from outside the rope. The **first** string is the base of the motif. Edit `around` to match the row width (3–24 beads), set `start_column` to the first worked column in round 1 (one-based), and select `travel` of `east` for increasing columns or `west` for decreasing columns. Set `copies` to the number of vertical motif copies, up to 240 rounds total. The PDF retains symbols when printed in grayscale.

The chart uses a half-pitch stagger. In zero-based working round r, its first bead has unwrapped angular position start − direction × r / 2, where start is the zero-based first column and direction is +1 east or −1 west. Floor the position, advance one column per stitch in the selected direction and wrap at the circumference. Odd zero-based rounds have their bead centers shifted half a pitch right. Seam dots in the preview mark the first bead worked in each round. This describes the program's chart coordinates. Bead shape, thread tension and stitch technique affect the physical result.

Seam phase carries across motif copies. At 12 around, 12 motif rounds shift the registered first stitch by six columns. Only after 24 rounds does the placement return to its original column and stagger. A color-symmetric motif can look repeated sooner. Exact seam-phase return after a whole number of motifs takes `2 × around / gcd(2 × around, motif_rounds)` copies. This does not establish how the ends of a physical bracelet will join.

## Work from the strand

The order file contains palette, geometry and `load_runs` in **actual needle order**. Each pair holds a color letter followed by its count. The PDF splits long runs at round checkpoints. The JSON may carry one run across the checkpoint. To inspect a corrected or transcribed sequence, edit a copy of the order and use `render` to export a new chart and sheet. `unwind` recovers a compact draft when the observed copies match and retains every round as one full-length draft when they differ. A total-length or palette error identifies the invalid input before any bundle is published.

The chart is a discrete bead arrangement. Physical swatching, finished length estimation and yarn or bead-size calibration are outside the measured results. JBead's proprietary file structure and other stitch-geometry conventions require conversion before use.

[Sources and craft context](docs/sources.md) · [Development and export checks](docs/iterations.md)

## Count a strand at the bench

The [three-angle rope study](examples/tideglass/faces.svg) turns the recovered chart through 0°, 120° and 240°. The angles make a motif spanning the flat chart's edges easier to inspect. This is an orthographic projection of the specified lattice.

To check a physical segment, count it from the end loaded **first** and write down independent observations. Write `N*5 T S T*3 S T` or individual letters. Whitespace separates tokens and `#` starts a comment. The checker accepts up to 12,000 observed beads. Choose the inclusive range from the printed sheet.

```sh
python bead_rung.py audit examples/tideglass.json examples/first-range.txt --from 1 --through 12
python bead_rung.py audit examples/tideglass.json examples/short-range.txt --from 1 --through 12
```

The first run matches. The second reports one missing N among loading positions 1–5. Each of these five positions gives exactly the same observed strand, so the report retains every candidate. A substitution names its chart cell. Extra beads are indexed relative to the observed segment. For multiple edits, the first differing position gives the maker a checkpoint for recounting. The exit codes are 0 for agreement, 1 for a differing strand and 2 for invalid input. Omit the bounds to check a whole strand.

With Poppler's `pdftotext` installed, run `python docs/prove_sample.py` to extract the color/count chips from both published PDF pages and compare their bead positions with the source chart. [Paper proof](docs/evidence/v3-paper-proof.txt) · [Bench transcripts](docs/evidence/v3-audit.txt)

[独立审查、反例与复验记录](docs/independent-review/README.md)
