"""Generate original synthetic PNG tiles on both sides of the dateline."""
from contextlib import closing
from pathlib import Path
import sqlite3
import struct
import sys
import zlib


def png(z, x, y):
    size = 256
    base = (30 + x * 17, 70 + y * 12, 100 + z * 15)
    pixels = bytearray()
    for j in range(size):
        pixels.append(0)
        for i in range(size):
            grid = (i % 32 < 2 or j % 32 < 2)
            coast = (i + j // 2 + x * 9) % 160 < 30 + y
            color = (200, 221, 213) if grid else (212, 154, 77) if coast else base
            pixels.extend(color)

    def chunk(tag, payload):
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(pixels), 9)) + chunk(b"IEND", b""))


def build(path):
    with path.open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""CREATE TABLE metadata(name TEXT, value TEXT);
        CREATE TABLE tiles(zoom_level INTEGER, tile_column INTEGER, tile_row INTEGER, tile_data BLOB);
        CREATE UNIQUE INDEX tile_index ON tiles(zoom_level,tile_column,tile_row);""")
        db.executemany("INSERT INTO metadata VALUES(?, ?)", [
            ("name", "Dateline survey grid"), ("format", "png"), ("minzoom", "2"),
            ("maxzoom", "3"), ("attribution", "Original synthetic grid by Tile Pier")])
        coords = [(2, 0, 1), (2, 0, 2), (2, 3, 1), (2, 1, 0),
                  (3, 0, 3), (3, 0, 4), (3, 7, 3), (3, 7, 4)]
        for z, x, y in coords:
            db.execute("INSERT INTO tiles VALUES(?,?,?,?)", (z, x, (1 << z) - 1 - y, png(z, x, y)))
        db.commit()


if __name__ == "__main__":
    build(Path(sys.argv[1]))
