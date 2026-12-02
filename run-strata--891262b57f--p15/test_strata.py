import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from strata import Store

HERE = Path(__file__).resolve().parent


def apply(db, op, **kw):
    return db.apply(dict(op=op, **kw))


def crash_process(root, stage):
    def fault(event):
        if event == stage:
            os._exit(81)
    with Store(root, fault=fault) as s:
        if stage.startswith("write"):
            apply(s, "put", key="b", value="&")
        else:
            apply(s, stage.split(".")[0])
    return 1


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "db"

    def test_versions_partial_and_bottom_compaction(self):
        with Store(self.path, 10, 8) as s:
            for op in [dict(op="put", key="a", value="old"), dict(op="delete", key="a"),
                       dict(op="put", key="b", value="new")]:
                s.apply(op)
                apply(s, "flush")
            apply(s, "compact", count=2)
            self.assertEqual(apply(s, "scan"), [["b", "new"]])
            top = s.state["runs"][0]
            self.assertIn(["a", 2, None], [json.loads(x) for x in (self.path / top["file"]).read_text().splitlines()])
            apply(s, "compact")
            self.assertEqual(s.state["runs"][0]["count"], 1)
            apply(s, "delete", key="b")
            apply(s, "flush")
            apply(s, "compact")
            self.assertEqual(s.state["runs"], [])
            apply(s, "put", key="a", value="again")
        with Store(self.path) as s:
            self.assertEqual(apply(s, "scan"), [["a", "again"]])

    def test_reference_across_reopens(self):
        keys = ["", "\n", "京", "😀", "A", "a", "ab", "á", "z"]
        for fan in (2, 3, 7):
            root = self.path.with_name(f"fan-{fan}")
            oracle = {}
            rng = random.Random(34007)
            for epoch in range(8):
                with Store(root, 3, fan) as s:
                    self.assertEqual(apply(s, "scan"), [list(x) for x in sorted(oracle.items())])
                    for _ in range(40):
                        k = rng.choice(keys)
                        op = rng.choices(["put", "delete", "flush", "compact", "get", "scan"],
                                         [27, 18, 6, 6, 25, 18])[0]
                        if op == "put":
                            oracle[k] = rng.choice(keys)
                            apply(s, op, key=k, value=oracle[k])
                        elif op == "delete":
                            oracle.pop(k, None)
                            apply(s, op, key=k)
                        elif op == "get":
                            self.assertEqual(apply(s, op, key=k), oracle.get(k))
                        elif op == "scan":
                            a, b = sorted(rng.sample(keys, 2))
                            self.assertEqual(apply(s, op, start=a, end=b), [
                                [q, oracle[q]] for q in sorted(oracle) if a <= q < b])
                        elif op == "compact":
                            apply(s, op, count=rng.randint(1, 5))
                        else:
                            apply(s, op)
                        self.assertEqual(apply(s, "scan"), [list(x) for x in sorted(oracle.items())])
                        self.assertEqual(apply(s, "get", key=k), oracle.get(k))

    def test_crash_boundaries_in_real_child(self):
        stages = ["write.wal", "flush.table", "flush.manifest", "flush.wal", "compact.table",
                  "compact.manifest", "compact.retired"]
        for index, stage in enumerate(stages):
            with self.subTest(stage=stage):
                root = self.path.with_name(f"crash-{index}")
                with Store(root) as s:
                    apply(s, "put", key="a", value="old")
                    apply(s, "flush")
                    apply(s, "delete", key="a")
                    if stage.startswith("compact"):
                        apply(s, "flush")
                p = subprocess.run([sys.executable, "-B", __file__, "crash", str(root), stage], check=False)
                self.assertEqual(p.returncode, 81)
                with Store(root) as s:
                    self.assertEqual(apply(s, "scan"), [["b", "&"]] if stage == "write.wal" else [])
                    expected = {t["file"] for t in s.state["runs"]}
                    self.assertEqual(expected, {p.name for p in root.glob("table-*.jsonl")})
                    self.assertEqual(apply(s, "put", key="c", value="x"), 4 if stage == "write.wal" else 3)
                with Store(root) as s:
                    self.assertEqual(apply(s, "get", key="c"), "x")
                    self.assertIsNone(apply(s, "get", key="a"))

    def test_torn_wal_and_complete_corruption(self):
        with Store(self.path) as s:
            apply(s, "put", key="", value="")
        wal = self.path / "WAL"
        intact = wal.read_bytes()
        with wal.open("ab") as f:
            f.write(b'{"data":')
        with Store(self.path) as s:
            self.assertEqual(s.metrics["torn_tail_bytes"], 8)
            self.assertEqual(apply(s, "get", key=""), "")
            self.assertEqual(wal.read_bytes(), intact)
        wal.write_bytes(intact.replace(b'"",1,""', b'"x",1,""'))
        with self.assertRaisesRegex(ValueError, "checksum"):
            Store(self.path)

    def test_manifest_table_checksum_and_lock(self):
        with Store(self.path, 1) as s:
            apply(s, "put", key="x", value="y")
            table = self.path / s.state["runs"][0]["file"]
            other = subprocess.run([sys.executable, "-B", str(HERE / "strata.py"), str(self.path), "inspect"],
                                   capture_output=True, text=True)
            self.assertEqual(other.returncode, 2)
            self.assertIn("already open", other.stderr)
        with self.assertRaisesRegex(ValueError, "differs"):
            Store(self.path, 2)
        manifest = self.path / "MANIFEST"
        good = manifest.read_bytes()
        manifest.write_bytes(good.replace(b'"checkpoint":1', b'"checkpoint":9'))
        with self.assertRaisesRegex(ValueError, "checksum"):
            Store(self.path)
        manifest.write_bytes(good)
        table.write_bytes(b'["x",1,"changed"]\n')
        with self.assertRaisesRegex(ValueError, "checksum"):
            Store(self.path)

    def test_invalid_trace_fails_before_apply(self):
        trace = self.path.with_name("ops")
        trace.write_text('{"op":"put","key":"a","value":"1"}\n{"op":"scan","start":"z","end":"a"}\n')
        p = subprocess.run([sys.executable, "-B", str(HERE / "strata.py"), str(self.path), "replay", str(trace)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn(":2:", p.stderr)
        self.assertFalse(self.path.exists())
        with Store(self.path) as s:
            for op in [dict(op="put", key="x", value=None), dict(op="compact", count=True),
                       dict(op="get", key="\ud800"), dict(op="scan", key="x")]:
                with self.assertRaises(ValueError):
                    s.apply(op)
            self.assertEqual(apply(s, "scan", start="x", end="x"), [])
            self.assertEqual(apply(s, "inspect")["seq"], 0)


if __name__ == "__main__":
    if sys.argv[1:2] == ["crash"]:
        sys.exit(crash_process(sys.argv[2], sys.argv[3]))
    unittest.main()
