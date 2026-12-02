# Permutation Press

Compile an ordered score into a reversible block-print edition. In **Undertow**, eight numbered blocks travel across two A4 sheets. Their carved channels join across the sides of the repeat. A small number in each block records its identity as the surrounding ink changes direction.

![First sheet of Undertow](evidence/proof-preview.png)

## Pull an impression

Use Python 3.9+ in this directory. The compiler and verifier use the standard library and work offline.

```sh
python3 -B press.py build examples/undertow.json /tmp/undertow-edition
python3 -B press.py rewind /tmp/undertow-edition/ledger.csv
python3 -B -m unittest -v
```

Choose a fresh output directory for each edition. Print the proof and inverse key at actual size. Place numbered blocks left to right as shown in row 000. Apply the stage mark beside that row to reach row 001. On the final row, its move closes the loop. The last state appears once at the top when sheets repeat.

| Edition file | Workshop use |
| --- | --- |
| [Proof 1](evidence/undertow/proof-01.svg) and [proof 2](evidence/undertow/proof-02.svg) | A4 sequence, row numbers, stage marks and a source digest. |
| [Inverse key](evidence/undertow/inverse-key.svg) | Identify each block by its glyph and ink. Look up the preceding row’s stage to reverse the move. |
| [Repeat](evidence/undertow/repeat.svg) | Continuous vector unit with 12 mm blocks, free of captions. Tile horizontally and vertically. |
| [Ledger](evidence/undertow/ledger.csv) | One transition per record with before/after tile IDs, canonical forward and inverse position cycles. |
| [Source](evidence/undertow/source.json) | Byte-identical editable score and block settings. Edit a copy, then build again. |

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
