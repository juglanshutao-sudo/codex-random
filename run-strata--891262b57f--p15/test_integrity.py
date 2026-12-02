"""Independent disk-layout and audit-mode regression cases."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from strata import Store, encoded, packed


HERE = Path(__file__).resolve().parent


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "db"
        self.manifest = self.db / "MANIFEST"

    def verify(self):
        return subprocess.run([sys.executable, "-B", str(HERE / "strata.py"), str(self.db), "verify"],
                              capture_output=True, text=True)

    def populate(self):
        with Store(self.db, 12, 8) as s:
            for key in ("a", "x", "b", "y"):
                s.apply({"op": "put", "key": key, "value": key})
                if key in {"x", "y"}:
                    s.apply({"op": "flush"})
            s.apply({"op": "put", "key": "m", "value": "only in WAL"})

    def test_read_only_tail_orphan_and_pending_key(self):
        self.assertNotEqual(self.verify().returncode, 0)
        self.assertFalse(self.db.exists())
        self.populate()
        extra = self.db / "table-00000091.jsonl"
        extra.write_bytes(b"uncommitted")
        with (self.db / "WAL").open("ab") as f:
            f.write(b'{"data":')
        before = {p.name: p.read_bytes() for p in self.db.iterdir()}
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"checkpoint": 4, "recovered_sequence": 5,
                         "verified_rows": 4, "verified_tables": 2, "orphan_files": [extra.name],
                         "wal_records_after_checkpoint": 1, "incomplete_tail_bytes": 8})
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.db.iterdir()})
        with Store(self.db) as s:
            self.assertEqual(s.apply({"op": "get", "key": "m"}), "only in WAL")
        self.assertFalse(extra.exists())
        clean = json.loads(self.verify().stdout)
        self.assertEqual(clean["incomplete_tail_bytes"], 0)

    def test_signed_but_wrong_metadata(self):
        self.populate()
        original = self.manifest.read_bytes()
        for field, replacement in [("max", "zzz"), ("count", 90), ("bytes", 1), ("level", False)]:
            with self.subTest(field=field):
                data = json.loads(original)["data"]
                data["runs"][0][field] = replacement
                self.manifest.write_bytes(packed(data))
                self.assertNotEqual(self.verify().returncode, 0)
                with self.assertRaises(ValueError):
                    Store(self.db)
        for field, value in [("format", True), ("flush_keys", 0), ("checkpoint", 1), ("next_id", 1)]:
            data = json.loads(original)["data"]
            data[field] = value
            self.manifest.write_bytes(packed(data))
            self.assertNotEqual(self.verify().returncode, 0)
        self.manifest.write_bytes(original)
        self.assertEqual(self.verify().returncode, 0)

    def test_signed_but_wrong_table_rows_and_age(self):
        self.populate()
        original = self.manifest.read_bytes()
        file = self.db / json.loads(original)["data"]["runs"][0]["file"]
        fixtures = [(["y", 4, "y"], ["b", 3, "b"]), (["b", 3, "b"], ["b", 4, "y"]),
                    (["b", 3, "b"], ["y", 3, "y"]), (["b", 2, "b"], ["y", 4, "y"]),
                    (["b", 3, 123], ["y", 4, "y"])]
        for rows in fixtures:
            with self.subTest(rows=rows):
                raw = b"".join(encoded(row) + b"\n" for row in rows)
                data = json.loads(original)["data"]
                data["runs"][0].update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                                       min=rows[0][0], max=rows[-1][0])
                file.write_bytes(raw)
                self.manifest.write_bytes(packed(data))
                self.assertNotEqual(self.verify().returncode, 0)
