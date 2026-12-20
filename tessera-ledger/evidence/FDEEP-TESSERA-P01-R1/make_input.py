"""Original sail and four channel-marker pairs. Coordinates are one-based (row, column)."""
from collections import Counter
from pathlib import Path
import json
from PIL import Image

base = Path(__file__).resolve().parent
rows = [list("A" * 24) for _ in range(12)]
for row in range(3, 9):
    for column in range(9 - (row - 3), 10):
        rows[row - 1][column - 1] = "H"
for column in range(3, 16):
    rows[8][column - 1] = "H"
for column in range(5, 14):
    rows[9][column - 1] = "H"
for row, column in [(1, 24), (2, 11), (6, 17), (11, 2)]:
    rows[row - 1][column - 1] = "B"
for row, column in [(2, 3), (4, 20), (10, 22), (12, 8)]:
    rows[row - 1][column - 1] = "J"
rows = ["".join(row) for row in rows]
palette = {"A":"#f2ebd5", "B":"#d9ca9d", "H":"#ac6958", "J":"#778895"}
counts = Counter("".join(rows))
stock = dict.fromkeys("ABCDEFGHIJ", 0)
stock.update(counts)
v1 = dict(stock, J=0, D=1)
v2 = dict(stock, B=0, D=1)
image = Image.new("RGB", (24,12))
image.putdata([tuple(bytes.fromhex(palette[c][1:])) for row in rows for c in row])
image.resize((240,120), Image.Resampling.NEAREST).save(base / "channel-sail.png")
(base / "field-input.json").write_text(json.dumps({
    "source":"channel-sail.png", "grid":[24,12], "rows":rows,
    "palette":palette, "unlimited_counts":dict(counts),
    "stocks":{"first":v1, "second":v2},
    "coordinates":"Rows top-to-bottom, columns left-to-right; both start at 1.",
    "license":"Original test drawing. CC0-1.0."
}, indent=2)+"\n")
