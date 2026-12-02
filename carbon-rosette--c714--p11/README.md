# Carbon Rosette · 复写花盘

An edition of folded-paper prints made from an ideal square sheet, a sequence of directed flat folds and a handful of punch dies. Follow a single leaf-shaped incision back through the packet to see how many times it returns on the unfolded sheet.

[![Moth hour, a dark violet sheet pierced into sixteen amber wings](evidence/moth-hour.png)](editions/moth-hour/print.svg)

**Moth hour, plate 01.** Four folds compress the sheet to a narrow sector. Sixteen punches form a family of petals, pinpricks and pointed nib marks. The openings reveal a warm backing, from persimmon at the heart to pale gold at the outer tips. The slight alternation in the violet stock registers the parity of the face reflections.

**Tidal comb, plate 02.** Three off-centre folds run a row of narrow incisions into a set of broken combs. Punch 14 crosses six faces. Two of the impressions retain only part of the original nib. Its red [witness plate](editions/tidal-comb/witness.svg) shows the folded die, each unfolded location and the proportion of the opening on each face.

[![Tidal comb, a teal sheet cut into uneven pale-green ribs](evidence/tidal-comb.png)](editions/tidal-comb/print.svg)

## Open or print

For Moth hour, the [finished impression](editions/moth-hour/print.svg) and [source key](editions/moth-hour/key.svg) are standalone SVGs. Open them in a browser or vector editor. The page measures 200 × 252 mm at 100% scale. Each key labels the original pieces by fold history. The [witness](editions/moth-hour/witness.svg) follows die 6 through the packet. The [trace](editions/moth-hour/trace.json) pairs the folded and unfolded vertices of each clipped fragment.

## Make an impression

Python 3.10+ with its standard library. Run from this directory.

```sh
python press.py scores/moth-hour.json proof/moth-hour
python press.py scores/tidal-comb.json proof/tidal-comb --follow 14
python -m unittest discover -s tests -v
```

To make a variation, copy the [original score](scores/moth-hour.json). Move the last oval toward the edge or change the offset of the last fold, then print to a fresh directory and compare the keys. Use `--follow N` to highlight a different punch on the witness sheet. The third plate shows up to eight sample faces ordered by coverage and all intersections appear in the trace. The four named files in the destination are replaced on rerun. Inkscape is optional for raster previews.

```sh
inkscape proof/moth-hour/print.svg --export-filename=proof/moth-hour.png --export-width=1000
```

## Score and trace

The sheet runs from −100 to 100 on both axes, with y increasing upward. Each fold is `[normal_angle_degrees, offset]`. The signed equation is `x*cos(angle) + y*sin(angle) − offset`. Material on the positive side turns across the line and lands on the stationary stack. Degrees are measured counterclockwise from the positive x axis. Each punch is `[kind, x, y, length, width, angle_degrees]` in the **folded** frame. The dies are `oval`, `lens`, `diamond` and asymmetric `nib`. Length and width set the unit profile's bounding box before rotation, with the nib's shallow side reaching 35% of its half-width.

`paper.py` clips each current convex face against both crease half-planes, reflects the moving part and reverses its stack order. It intersects each finite punch with each surviving face. Reversing that face's reflection history gives the original cutout polygon. A zero-area touch yields no fragment. A cut crossing a seam can form two fragments of one continuous hole. Overlapping punches combine in the print's luminance mask. Fragment counts describe the individual punch/face intersections, including repeated perforation of already-open areas.

The analytic model assumes zero thickness and full straight folds across the packet. Smooth die outlines use polygon approximations. Partial turns, tearing, springback and three-dimensional folding are outside this model. To bound work, each score allows up to seven folds and 96 punches. Scores carry original geometry and a seven-color palette. All geometry is deterministic.

## Workshop record

The value of this print edition is artistic and educational. Its visual rhythm is constrained by executable folds. No audience or market study is claimed. The core tests cover independent hand-computed coordinates, crease grazing, slight overhang, conservation of sheet area, oblique forward replay and deterministic SVG/JSON export. See [workshop iterations](docs/iterations.md), [related work](docs/references.md), and [test output](evidence/tests-v3.txt).

Author `/root/p11`. Original code, scores and artwork are available under the MIT license.

[独立审查、反例与复验记录](docs/independent-review/README.md)
