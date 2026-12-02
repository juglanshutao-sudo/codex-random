from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from btree_map import AuditError, audit
from examples.make_fixture import make


ROOT = Path(__file__).resolve().parents[1]


class SpaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "the #book?.db"

    def execute(self, sql):
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript(sql)
            db.commit()

    def test_full_chain_and_budgets(self):
        make(self.path)
        r = audit(self.path, verify=True, pages=True)
        self.assertEqual(r["file_pages"], r["tree_pages"] + sum(r["allocation"].values()))
        self.assertEqual({(p["family"], p["kind"]) for p in r["pages"]}, {
            ("index", "internal"), ("index", "leaf"), ("table", "internal"),
            ("table", "leaf"), ("overflow", "overflow")})
        for page in r["pages"]:
            self.assertEqual(sum(page[k] for k in ("unused", "structure", "reserved", "payload")), 512)
        by_number = {p["page"]: p for p in r["pages"]}
        last = next(p for p in r["pages"] if p.get("next_page") == 0 and
                    p["previous_page"] != p["origin_page"])
        cell_page = audit(self.path, inspect=last["origin_page"])["inspection"]
        cell = cell_page["cell_detail"][last["origin_slot"]]
        cursor = cell["overflow"]
        total = cell["local_payload"]
        while cursor:
            overflow = by_number[cursor]
            total += overflow["payload"]
            cursor = overflow["next_page"]
        self.assertEqual(total, cell["total_payload"])

    def test_max_page_empty_root_signed_rowid_and_utf16(self):
        self.execute("""
            PRAGMA page_size=65536;
            PRAGMA encoding='UTF-16le';
            CREATE TABLE "档案"(v);
            CREATE TABLE empty(v);
            INSERT INTO "档案"(rowid, v) VALUES(-9223372036854775808, null);
        """)
        r = audit(self.path, verify=True, tree="档案")
        row = audit(self.path, inspect=r["trees"][0]["root"])["inspection"]
        self.assertEqual(row["cell_detail"][0]["rowid"], -(1<<63))
        e = audit(self.path, tree="empty")["trees"][0]
        self.assertEqual(e["unused"], 65536 - 8)

    def test_dbstat_name_collision_and_minimum_cells(self):
        self.execute("CREATE TABLE dbstat(v); INSERT INTO dbstat VALUES(NULL),(NULL);")
        r = audit(self.path, tree="dbstat", verify=True)
        self.assertEqual(r["trees"][0]["pages"], 1)

    def test_freelist_and_pointermap(self):
        make(self.path, vacuum="incremental")
        r = audit(self.path, inspect=2, verify=True)
        a = r["allocation"]
        self.assertGreater(a["pointer_map"], 1)
        self.assertGreater(a["freelist_trunk"], 1)
        self.assertEqual(r["inspection"]["kind"], "pointer_map")
        b = self.path.read_bytes()
        trunk = int.from_bytes(b[32:36], "big")
        panel = audit(self.path, inspect=trunk)["inspection"]
        leaf = panel["leaf_pages"][0]
        self.assertEqual(audit(self.path, inspect=leaf)["inspection"]["trunk"], trunk)
        self.assertEqual(r["tree_pages"] + sum(a.values()), r["file_pages"])
        # A reverse link is independent of traversal from the b-tree root.
        data = bytearray(b)
        data[512] = 7
        self.path.write_bytes(data)
        with self.assertRaisesRegex(AuditError, "pointer map 2"):
            audit(self.path)

    def test_individual_fragment_gap(self):
        self.execute("""PRAGMA page_size=512; CREATE TABLE t(s);
                     INSERT INTO t VALUES('aaaaaa'),('bbbbbb'),('cccccc'),('dddddd');""")
        b = bytearray(self.path.read_bytes())
        pointers = b[520:528]
        b[515:517] = (3).to_bytes(2, "big")
        b[519] = 10
        b[520:526] = pointers[:2] + pointers[4:8]
        self.path.write_bytes(b)
        with self.assertRaisesRegex(AuditError, "three-byte fragment"):
            audit(self.path)

    def test_cli_export_reopen_errors_and_input_unchanged(self):
        make(self.path)
        original = self.path.read_bytes()
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT/"btree_map.py"), str(self.path), *args],
                                  capture_output=True)
        p = run("--tree", "archive", "--pages", "--json", "--verify")
        self.assertEqual(p.returncode, 0, p.stderr)
        export = self.path.parent / "archive.json"
        export.write_bytes(p.stdout)
        r = json.loads(export.read_bytes())
        self.assertEqual(len(r["pages"]), r["trees"][0]["pages"])
        self.assertTrue(all(p["tree"] == "archive" for p in r["pages"]))
        self.assertEqual(self.path.read_bytes(), original)
        self.assertIn(b"unknown tree", run("--tree", "nonexistent").stderr)
        self.assertIn(b"outside the database", run("--page", "0").stderr)
        # A live WAL can hold committed pages absent from the main file.
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("INSERT INTO settings VALUES('new', 'value')")
            db.commit()
            blocked = run()
            self.assertEqual(blocked.returncode, 1)
            self.assertIn(b"-wal data present", blocked.stderr)
        self.assertEqual(run("--verify").returncode, 0)

    def test_small_input_and_trailing_byte(self):
        self.path.write_bytes(b"truncated")
        with self.assertRaisesRegex(AuditError, "100-byte header"):
            audit(self.path)
        self.path.unlink()
        make(self.path)
        with self.path.open("ab") as file:
            file.write(b"x")
        with self.assertRaisesRegex(AuditError, "inside a database page"):
            audit(self.path)


if __name__ == "__main__":
    unittest.main()
