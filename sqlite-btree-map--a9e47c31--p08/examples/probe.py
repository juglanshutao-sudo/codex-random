"""V0 experiment. Compare the first spilling index cell with SQLite's dbstat."""
from pathlib import Path
import sqlite3
import tempfile
from make_fixture import make

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "fixture.db"
    make(path)
    raw = path.read_bytes()
    db = sqlite3.connect(path)
    rows = db.execute("SELECT pageno, path, payload FROM dbstat WHERE name='by_label' AND pagetype='overflow' ORDER BY path").fetchall()
    block, chain_path, expected = rows[0]
    tree_path, slot = chain_path.split("+")[0].rsplit("/", 1)
    parent, kind = db.execute("SELECT pageno, pagetype FROM dbstat WHERE name='by_label' AND path=?", (tree_path + "/",)).fetchone()
    page = raw[(parent-1)*512:parent*512]
    interior = kind == "internal"
    ptr = (12 if interior else 8) + 2 * int(slot, 16)
    cell = int.from_bytes(page[ptr:ptr+2], "big")
    at = cell + (4 if interior else 0)
    # This specific index key has a two-byte payload length.
    assert 128 <= page[at] and page[at+1] < 128
    size = (page[at] & 127) * 128 + page[at+1]
    min_local = (512-12)*32//255-23
    candidate = min_local + (size-min_local) % 508
    local = candidate if candidate <= (512-12)*64//255-23 else min_local
    pointer = int.from_bytes(page[at+2+local:at+6+local], "big")
    assert pointer == block and size-local == expected
    print(f"SQLite {sqlite3.sqlite_version}: {kind} index page={parent} slot={slot} cell_offset={cell} payload={size} local={local} overflow={pointer} remote={expected} dbstat_match=True")
    db.close()
