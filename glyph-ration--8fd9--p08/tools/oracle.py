"""Independently render the two archived panels with FreeType and compare pixels."""
import hashlib
import json
from pathlib import Path
import freetype

root = Path(__file__).resolve().parents[1]
face = freetype.Face(str(root / "examples/5x7.bdf"))
face.select_size(0)
print("FreeType", freetype.version(), "strike height", face.size.height // 64)
for label, filename in (("panel", "panel"), ("fixed", "panel-fixed")):
    proof = json.loads((root / f"evidence/{label}.json").read_text())
    copy = (root / f"examples/{filename}.txt").read_text(encoding="utf-8")
    rows = [bytearray(8) for _ in range(32)]
    glyph_count = outside = 0
    for li, line in enumerate(copy.splitlines()):
        pen = 0
        ink = set()
        baseline = face.size.ascender // 64 + li * (face.size.height // 64)
        for ch in line:
            glyph = face.get_char_index(ord(ch))
            if not glyph:
                continue
            face.load_glyph(glyph, freetype.FT_LOAD_RENDER)
            slot = face.glyph
            bitmap = slot.bitmap
            data = bytes(bitmap.buffer)
            for y in range(bitmap.rows):
                for x in range(bitmap.width):
                    if data[y * bitmap.pitch + x // 8] & (128 >> (x % 8)):
                        ink.add((pen + slot.bitmap_left + x, baseline - slot.bitmap_top + y))
            pen += slot.advance.x // 64
            glyph_count += 1
        clipped = 0
        for x, y in ink:
            if 0 <= x < 64 and 0 <= y < 32:
                rows[y][x // 8] |= 128 >> (x % 8)
            else:
                clipped += 1
        assert clipped == proof["lines"][li]["clipped"]
        assert pen == proof["lines"][li]["advance"]
        outside += clipped
    data = b"".join(rows)
    assert glyph_count == proof["covered"]
    assert data == bytes.fromhex("".join(proof["rows_hex"]))
    assert (root / f"evidence/{label}.pbm").read_bytes() == b"P4\n64 32\n" + data
    print(label, "matches all 2048 pixels; covered", glyph_count, "outside", outside,
          "raster sha256", hashlib.sha256(data).hexdigest())
