# Permutation Press

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

Compile an ordered score into a reversible block-print edition. In **Undertow**, eight numbered blocks travel across two A4 sheets. Their carved channels join across the sides of the repeat. A small number in each block records its identity as the surrounding ink changes direction.

![First sheet of Undertow](evidence/proof-preview.png)

## Pull an impression

Use Python 3.9+ in this directory. The compiler and verifier use the standard library and work offline.

```sh
python3 -B press.py build examples/undertow.json /tmp/undertow-edition
python3 -B press.py rewind /tmp/undertow-edition/ledger.csv --source examples/undertow.json
python3 -B -m unittest -v
```

Choose a fresh output directory for each edition. Print the proof and inverse key at actual size. Place numbered blocks left to right as shown in row 000. Apply the stage mark beside that row to reach row 001. On the final row, its move closes the loop. The last state appears once at the top when sheets repeat.

| Edition file | Workshop use |
| --- | --- |
| [Proof 1](evidence/undertow/proof-01.svg) and [proof 2](evidence/undertow/proof-02.svg) | A4 sequence, row numbers, stage marks and a source digest. |
| [Inverse key](evidence/undertow/inverse-key.svg) | Identify each block by its glyph and ink. Look up the preceding row’s stage to reverse the move. |
| [Repeat](evidence/undertow/repeat.svg) | Continuous vector unit at the chosen block size. Tile horizontally and vertically. |
| [Carving sheet](evidence/undertow/block-faces.svg) | Black working drawings of every block, with a correctly oriented impression, its reversed carving face, crop marks and a 50 mm scale. |
| [Ledger](evidence/undertow/ledger.csv) | One transition per record with before/after tile IDs, canonical forward and inverse position cycles. |
| [Source](evidence/undertow/source.json) | Byte-identical editable score and block settings. Edit a copy, then build again. |

## Make a relief block

Print the carving sheet at 100% and measure its 50 mm bar. Cut the block to the square indicated by the four crop marks. For hand tracing, copy the **BLOCK FACE** drawing as seen. Black areas stay raised and take ink. For a face-down transfer, start with **PULL** so that the transfer itself supplies the reversal. Match the test impression against PULL before arranging your blocks by the proof rows. The colour beside each block ID is the intended ink.

The optional integer `block_mm` sets the carving squares and repeat pitch from 12 to 24 mm. Undertow uses the 12 mm default. The Silt example uses 24 mm blocks, with 0.432 mm inner strokes versus 0.216 mm at 12 mm. The proof sheet uses its own scale so that every row fits on A4.

The standalone rewind checks the pass count, ordered stage marks, stable moves and closure. A consistent renaming across every pass is internally valid. Supply `--source` to compare the marks and position moves with the authored score. The printed digest points to the original source bytes; the CSV describes position changes only.

## Engrave a score

Copy [Undertow](examples/undertow.json) or the five-letter [Silt](examples/undertow-short.json) study. Each block has a unique one-character glyph, an RGB ink, a quarter-turn orientation (0 or 1) and 2–6 carved bands. Blocks acquire IDs 1 through N in inventory order. The program accepts 2–12 blocks, 1–16 stages and at most 240 printed rows per edition.

| Expression | Effect on positions |
| --- | --- |
| `(1 2 3)` | Move the block in 1 to 2, 2 to 3, and 3 to 1. Unlisted positions hold. |
| `A > B` | Execute the left expression first, then the right. Here A and B stand for expressions. |
| `flip(2:5)` | Reverse the inclusive contiguous block of positions 2 through 5. |
| `[(1 2 3) > flip(3:4)]^-1` | Group a composition and run its inverse. Any signed integer exponent works. |
| `()` or `(1 2)^0` | Hold every position for one stage. |

Starting with ABCDE, `(1 2 3) > flip(3:4)` gives CADBE. Its canonical inverse is `(1 3 4 2)`, which restores ABCDE. A stage can return to a previous row early. Completion also requires returning to the beginning of the *score*. The order of the composed pass is the least common multiple of its disjoint cycle lengths. The compiler checks that order before expanding rows.

The SVG contains editable text with generic serif/sans/monospace font families. Exact letter shapes depend on the print system. This edition uses RGB geometry and offers neither spot-colour separations nor a guarantee that an arbitrary score is ringable. [Reference comparisons](REFERENCES.md) · [Version evidence](VERSIONS.md)
