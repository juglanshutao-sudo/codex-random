"""V0 probe: interpret an asymmetric two-byte-wide glyph with FreeType."""
from pathlib import Path
import freetype

face = freetype.Face(str(Path(__file__).resolve().parents[1] / "tests/offset.bdf"))
face.select_size(0)
face.load_char("f", freetype.FT_LOAD_RENDER)
slot = face.glyph
bitmap = slot.bitmap
rows = []
for y in range(bitmap.rows):
    start = y * bitmap.pitch
    row = bytes(bitmap.buffer[start:start + bitmap.pitch])
    rows.append("".join(f"{value:08b}" for value in row)[:bitmap.width])
print("FreeType", freetype.version(), "bearing", slot.bitmap_left, slot.bitmap_top,
      "advance", slot.advance.x // 64, "width", bitmap.width)
print(*rows, sep="\n")
assert (slot.bitmap_left, slot.bitmap_top, slot.advance.x // 64) == (-2, 3, 3)
assert rows == ["001100001", "111110000", "001000000", "010000001"]
