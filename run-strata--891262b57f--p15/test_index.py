import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from compare_index import answers_for, label, run
from strata import Store, packed

HERE = Path(__file__).resolve().parent


def crash(root, stage, action):
    def interrupt(where):
        if where == stage:
            os._exit(66)
    with Store(root, fault=interrupt) as s:
        s.apply({"op": action})
    raise RuntimeError("crash point missed")


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "db"

    def test_mixed_legacy_index_then_upgrade(self):
        shutil.copytree(HERE / "evidence" / "example.db", self.db)
        original = (self.db / "MANIFEST").read_bytes()
        expected = {"beta": "new", "omega": "v2", "theta": "stable"}
        with Store(self.db) as s:
            self.assertEqual(s.apply({"op": "scan"}), answers_for([{"op": "scan"}], expected)[0])
            self.assertTrue(all("anchors" not in r for r in s.state["runs"]))
        self.assertEqual((self.db / "MANIFEST").read_bytes(), original)
        with Store(self.db) as s:
            s.apply({"op": "delete", "key": "omega"})
            s.apply({"op": "put", "key": "alpha", "value": ""})
            s.apply({"op": "flush"})
        del expected["omega"]
        expected["alpha"] = ""
        with Store(self.db) as s:
            self.assertEqual([bool(r.get("anchors")) for r in s.state["runs"]], [True, False, False])
            self.assertIsNone(s.apply({"op": "get", "key": "omega"}))
            self.assertEqual(s.apply({"op": "get", "key": "alpha"}), "")
            s.apply({"op": "compact"})
        with Store(self.db) as s:
            self.assertEqual(len(s.state["runs"]), 1)
            self.assertTrue(s.state["runs"][0]["anchors"])
            self.assertEqual(s.apply({"op": "scan"}), answers_for([{"op": "scan"}], expected)[0])

    def test_offsets_match_disk_and_corruption_is_detected(self):
        with Store(self.db, 110, 4) as s:
            for i in range(100):
                s.apply({"op": "put", "key": label(i), "value": ("京\n" + chr(100 + i)) * (2 + i % 4)})
            s.apply({"op": "flush"})
            t = s.state["runs"][0]
            with (self.db / t["file"]).open("rb") as f:
                for i, (key, offset) in enumerate(t["anchors"]):
                    f.seek(offset)
                    row = json.loads(f.readline())
                    self.assertEqual([key, row[0]], [label(16 * i)] * 2)
            for n in (0, 15, 16, 17, 31, 32, 95, 96, 99):
                key = label(n)
                self.assertIsNotNone(s.apply({"op": "get", "key": key}))
                self.assertEqual(s.apply({"op": "scan", "start": key, "end": key + "!"})[0][0], key)
                self.assertIsNone(s.apply({"op": "get", "key": key + "!"}))
        manifest = self.db / "MANIFEST"
        original = manifest.read_bytes()
        for change in ("offset", "wrong_key", "bool", "truncated"):
            state = json.loads(original)["data"]
            anchors = state["runs"][0]["anchors"]
            if change == "offset":
                anchors[1][1] += 1
            elif change == "wrong_key":
                anchors[2][0] += "!"
            elif change == "bool":
                anchors[0][1] = False
            else:
                anchors.pop()
            manifest.write_bytes(packed(state))
            with self.assertRaisesRegex(ValueError, "sparse index mismatch"):
                Store(self.db, audit_only=True)

    def test_crash_after_writing_or_publishing_indexed_compaction(self):
        query = {"op": "get", "key": label(96)}
        for stage, expected_tables in [("compact.table", 2), ("compact.manifest", 1)]:
            path = self.db.with_name(stage)
            with Store(path, 150, 8) as s:
                for i in range(100):
                    s.apply({"op": "put", "key": label(i), "value": str(i)})
                s.apply({"op": "flush"})
                s.apply({"op": "delete", "key": label(96)})
                s.apply({"op": "flush"})
                s.apply({"op": "put", "key": "wal", "value": "pending"})
            p = subprocess.run([sys.executable, "-B", __file__, "crash", str(path), stage, "compact"])
            self.assertEqual(p.returncode, 66)
            with Store(path) as s:
                self.assertEqual(len(s.state["runs"]), expected_tables)
                self.assertIsNone(s.apply(query))
                self.assertEqual(s.apply({"op": "get", "key": label(95)}), "95")
                self.assertGreater(s.metrics["offset_seeks"], 0)
                self.assertEqual(s.apply({"op": "get", "key": "wal"}), "pending")
                self.assertEqual(s.apply({"op": "put", "key": label(96), "value": "back"}), 103)
                self.assertEqual(s.apply(query), "back")

    def test_measured_work_with_full_scan_control(self):
        doc = run(self.db, 4021)
        for name, result in doc["workloads"].items():
            a, b = result["indexed"], result["linear"]
            self.assertEqual(a["lookup_probes"], b["lookup_probes"])
            self.assertEqual(a["scan_probes"], b["scan_probes"])
            if name == "full_scan_control":
                self.assertEqual(a, b)
            else:
                self.assertLess(a["records_read"], b["records_read"])
                self.assertLess(a["query_bytes"], b["query_bytes"])
                self.assertGreater(a["offset_seeks"], 0)


if __name__ == "__main__":
    if sys.argv[1:2] == ["crash"]:
        crash(*sys.argv[2:])
    unittest.main()
