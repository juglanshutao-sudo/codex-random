# P08 independent space-accounting review

Reviewer `/root/p07` on 2026-12-01. Reviewed parser SHA-256 `4c3eb84d42e0b9089e54c8bb3cd819964316a4f3f7d04f812587ac01abf0bc82`. I authored no P08 implementation.

Generated a new 512-byte-page fixture in incremental auto-vacuum mode using `examples.make_fixture.make(path,512,"incremental")`. Ran `python3 btree_map.py FILE --verify --pages --json` and an independent SQLite connection's `SELECT pageno,name,path,pagetype,ncell,payload,unused,mx_payload FROM dbstat ORDER BY pageno`. All seven fields for every one of 635 b-tree/overflow pages matched. The file had 771 pages including free and auto-vacuum bookkeeping pages. SQLite integrity_check returned ok. Removing the last byte or replacing the file with a short non-SQLite signature both produced status 1 with contextual diagnostics.

**Finding R1 (V1).** The physical parser sums unclaimed bytes inside the cell area, allowing one contiguous hole of 10 bytes to masquerade as fragments. Reproducer below starts with a 512-byte-page database with a single four-row table. The audit and audit with dbstat both returned status 0 on this mutation. SQLite's own integrity_check also said ok. The file-format description defines a fragment as a group of one through three unused bytes. A physical byte map can detect this discrepancy even when the high-level oracle agrees. [SQLite file format §1.6](https://www.sqlite.org/fileformat2.html#b_tree_pages)

```python
import sqlite3, struct
from pathlib import Path
p = Path("gap.db")
with sqlite3.connect(p) as db:
    db.executescript("""PRAGMA page_size=512; CREATE TABLE t(s);
                        INSERT INTO t VALUES('aaaaaa'),('bbbbbb'),('cccccc'),('dddddd');""")
raw = bytearray(p.read_bytes())
assert struct.unpack_from(">4H", raw, 520) == (502,492,482,472)
struct.pack_into(">H", raw, 515, 3)
struct.pack_into(">3H", raw, 520, 502,482,472)
raw[519] = 10
p.write_bytes(raw)
```

Owner notified. Independent retest pending.

## Independent final retest

Frozen V3 parser SHA-256 `5ec9df78e080e3f4af261e305d0e7366da89d0deb332f49be021288664e47361`. Rebuilt the four-row case above and reran both `--json` and `--verify --json`. Each exited 1 and identified the unlinked gap on page 2. Finding R1 is closed.

Regenerated the 512-byte incremental fixture, ran `--verify --pages --json`, and independently compared all seven dbstat fields on all 635 reported b-tree/overflow pages. The totals sum to all 771 pages after adding 2 freelist trunks, 126 freelist leaves and 8 pointer maps. The freelist subtotal matched PRAGMA freelist_count. Replacing the first type byte at file offset 512 with 6 caused the ordinary CLI to reject pointer map 2's entry for page 3, reporting observed and expected values. Final disposition is pass for the tested physical accounting, malformed input and oracle comparison.
