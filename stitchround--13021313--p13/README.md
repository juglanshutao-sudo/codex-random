# Stitchround · 环针谱

Compile a continuous-round crochet design into a printable working sheet, a stitch-to-stitch chart, and a bidirectional source map. The bundled **Tidepool thimble** is an original six-round open cup study for holding a removable marker. The sample is computationally checked; dimensions and finished fit have not been tested in yarn.

## Make a working copy

Requires Python 3.9 or newer. From this directory:

```sh
python3 stitchround.py examples/tidecup.round -o build
python3 -m unittest discover -s tests -v
```

Open `build/print.html` locally and use the browser print dialog. For the sample, page 1 accompanies the hook, page 2 charts stitch placement, and page 3 indexes all 15 increases and decreases. Read the last row to locate old stitches 4.17 and 4.18, new stitch 5.15 and the third occurrence of the decrease at source line 8, column 11. The ready-to-print [three-page PDF](evidence/visual/tidepool.pdf) includes all three sheets. The project includes a ready-made copy in [demo/print.html](demo/print.html). Choose a fresh or empty output folder for each edition. The compiler publishes the four files together. Rerunning an identical edition succeeds without rewriting it. An invalid pattern, conflicting destination or source alias exits with status 2 and leaves existing results untouched.

- `worksheet.txt` has instructions, a checkbox per round and a final count.
- `chart.svg` plots new tops and parent links. Read from the inner round, moving counterclockwise from 12 o’clock. This is a normalized view of topology. Ring radii do not predict fabric shape.
- `map.json` names stitches as round.position (both one-based). Each stitch lists its parent and child IDs, cyclic successor and source location. Repeat frames give the column of each star and its occurrence number, outermost first. A ring stitch is made into the central adjustable loop, represented by an empty parent list. The lateral successor wraps to the first stitch of the same round for traversal; the working yarn continues to the next round.

## Author a source

```text
title Pebble study
note Use smooth yarn and a removable marker.
ring 4
R2: inc dec sc
finish Fasten off and weave in the ends.
```

One instruction per line, case-sensitive. A hash starts a comment. A foundation `ring N` works N sc into a magic ring and forms R1. Subsequent rounds must be consecutively numbered. Each starts at the marker. `sc` uses one previous top and makes one. `inc` uses one and makes two. `dec` works sc2tog over two consecutive tops, making one. The compiler checks consumption before crossing the marker, and checks that the sequence reaches the marker at its end.

```text
sequence = term { term }
term     = ( "sc" | "inc" | "dec" | "(" sequence ")" ) [ "*" count ]
```

Counts are 1–512. Limits are 64 rounds, 512 stitches per round, 12 nested groups and 4096 characters per line. Optional `title`, `note` and `finish` carry plain text. Multiple notes print in order. A topology check cannot detect a designer who intended a different order with the same totals; use the per-stitch map to compare placement.

## Reproduce the checks

```sh
python3 evidence/probe.py
python3 evidence/external_check.py
python3 stitchround.py examples/short.round
python3 stitchround.py examples/marker-slip.round
```

The last two commands intentionally exit 2. Compare stderr to `evidence/v1-short.txt` and `evidence/v1-over.txt`. [Build stages](evidence/stages.md) and [design basis](evidence/design.md) record the acceptance criteria, practitioner workflow, reference comparison and limits.
