# Workshop register

## V0 · From a puncture back to its sheet

Check a diagonal inverse image by swapping coordinates. A generic point on the folded triangle has two source positions, a crease point has one, and a hole beyond the paper misses. Run `python tests/spike.py`. The transcript is in `evidence/spike.txt`. The point model cannot describe how a wide punch cuts half a footprint at a crease. V1 therefore carries finite convex footprints and clips each one to the actual surviving layer.

## V1 · A complete print and its source key

Implement two-sided clipping, stack reversal, finite punch/face intersections and reverse isometries in `paper.py`. Print the sorted stack into a two-leaf edition and a machine-readable geometry ledger. Compare four print designs: a lace doily on white left the fold structure invisible; a blueprint emphasized the crease over the puncture; a black-on-white linocut flattened the backing; the selected violet stock and amber backing let the cut and face parity read at once. Use the source key for technical markings.

Run `python press.py scores/moth-hour.json editions/moth-hour`. Result: 16 faces, 256 positive-area cut fragments and two 200 × 252 mm SVGs. Run `python -m unittest discover -s tests -v`; the six cases passed in `evidence/tests-v1.txt`. Inkscape reopened both saved SVGs and produced the 620-pixel proofs in `evidence/`. The cutwork reads clearly on the printed plate. On the source key, the layer words interrupt some cuts and the final packet itself is absent. The regular first edition also leaves edge clipping invisible to a viewer. Both gaps motivate the next edition and folded-state proof.

## V3 · Unequal impressions and a folded witness

Develop a second score with three offset, oblique crease lines. The teal plate spreads a row of 33 individually placed dies through eight unequal faces and deliberately lets the comb taper into the paper edges. It generated 217 positive-area fragments. The source key now has a companion process plate. Its common-scale sequence shows the packet contracting. A detail pairs the selected punch and all of its inverse images. The last row draws each sampled cut against the full die contour and prints its layer word and retained area. A total miss is a valid result with an explicit empty witness.

Run `python press.py scores/tidal-comb.json editions/tidal-comb --follow 14`. The independently reopened XML and JSON have six hits, with coverage of 20.6%, 68.6% and four full die footprints. Repeating the score with `--follow 33` selects a different set of boundaries. Invalid punch selection exits before it changes an existing edition. Inkscape reopened both final impressions, both source keys and both process plates. Visually inspected proof PNGs are stored in `evidence/`. The second print visibly breaks mirror symmetry and its witness shows unequal apertures in the final row. The largest packets use eight area-ranked witness samples to retain printable type sizes; the output JSON includes every fragment. The model still assumes ideal flat paper.

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v` passed all eight tests. See `evidence/tests-v3.txt`. This records the owner's geometry, CLI and visual checks. The independent V2 review is tracked separately by the batch coordinator.

## Review correction · witness clipping

An independent reviewer placed an unselected die above the packet. Its outline crossed into the preceding fold sequence. The witness now clips the packet group in page coordinates, retaining any visible part of off-sheet dies within its own panel. Both published witness SVGs and previews were regenerated.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `0da87be38e7495130b42a6cb8e27ce3ba0ae632b`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
