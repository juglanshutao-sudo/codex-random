# Workshop register

## V0 · From a puncture back to its sheet

Check a diagonal inverse image by swapping coordinates. A generic point on the folded triangle has two source positions, a crease point has one, and a hole beyond the paper misses. Run `python tests/spike.py`. The transcript is in `evidence/spike.txt`. The point model cannot describe how a wide punch cuts half a footprint at a crease. V1 therefore carries finite convex footprints and clips each one to the actual surviving layer.

## V1 · A complete print and its source key

Implement two-sided clipping, stack reversal, finite punch/face intersections and reverse isometries in `paper.py`. Print the sorted stack into a two-leaf edition and a machine-readable geometry ledger. Compare four print designs: a lace doily on white left the fold structure invisible; a blueprint emphasized the crease over the puncture; a black-on-white linocut flattened the backing; the selected violet stock and amber backing let the cut and face parity read at once. Use the source key for technical markings.

Run `python press.py scores/moth-hour.json editions/moth-hour`. Result: 16 faces, 256 positive-area cut fragments and two 200 × 252 mm SVGs. Run `python -m unittest discover -s tests -v`; the six cases passed in `evidence/tests-v1.txt`. Inkscape reopened both saved SVGs and produced the 620-pixel proofs in `evidence/`. The cutwork reads clearly on the printed plate. On the source key, the layer words interrupt some cuts and the final packet itself is absent. The regular first edition also leaves edge clipping invisible to a viewer. Both gaps motivate the next edition and folded-state proof.
