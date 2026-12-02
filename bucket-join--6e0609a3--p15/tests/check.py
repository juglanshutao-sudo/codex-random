"""真 CLI 和 SQLite（无列亲和性的键）之间的袋等值对照。"""
from collections import Counter
from pathlib import Path
import json
import os
import random
import resource
import signal
import time
import sqlite3
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / ".build/bucketjoin"


def row(key, payload):
    if key is None:
        tag = b"\x00"
    elif type(key) is int:
        tag = b"\x01" + struct.pack(">q", key)
    else:
        tag = b"\x02" + key.encode()
    body = struct.pack(">I", len(tag)) + tag + payload.encode()
    return struct.pack(">I", len(body)) + body


def sqlite_pairs(left, right):
    with sqlite3.connect(":memory:") as db:
        db.executescript("create table a(k,p text); create table b(k,p text);")
        db.executemany("insert into a values(?,?)", left)
        db.executemany("insert into b values(?,?)", right)
        return Counter(db.execute("select a.k,a.p,b.p from a join b on a.k=b.k"))


class Check(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.spill = self.base / "spill"
        self.spill.mkdir()
        self.left = self.base / "left"
        self.right = self.base / "right"
        self.output = self.base / "pairs"

    def inputs(self, left, right):
        for path, rows in [(self.left, left), (self.right, right)]:
            path.write_bytes(b"".join(row(k, p) for k, p in rows))

    def join(self, *args, ok=True, limit=None):
        command = [str(EXE), str(self.left), str(self.right), "--tmp", str(self.spill),
                   "--budget", "480", "--record-max", "88", "--fanout", "3", *map(str, args)]
        child = subprocess.run(command, capture_output=True, text=True, preexec_fn=limit)
        self.assertEqual(list(self.spill.iterdir()), [])
        if ok:
            self.assertEqual(child.returncode, 0, child.stderr)
            report = json.loads(child.stdout)
            self.assertLessEqual(report["managed_peak_used_bytes"], report["budget_bytes"])
            self.assertEqual(report["reserved_bytes"], report["budget_bytes"])
            return report
        self.assertNotEqual(child.returncode, 0)
        self.assertTrue(child.stderr.strip())
        return child

    def diff(self, left, right, *extra, limit=None):
        self.inputs(left, right)
        report = self.join("--output", self.output, *extra, limit=limit)
        unpack = subprocess.run([sys.executable, str(ROOT/"rows.py"), "pairs", str(self.output)],
                                capture_output=True, check=True, text=True)
        bag = Counter(tuple(json.loads(line)) for line in unpack.stdout.splitlines())
        expected = sqlite_pairs(left, right)
        self.assertEqual(bag, expected)
        self.assertEqual(report["pairs"], sum(expected.values()))
        return report

    def test_hot_replay(self):
        left = [("hot", f"L{i}") for i in range(31)]
        right = [("hot", f"R{i}") for i in range(37)]
        r = self.diff(left, right)
        self.assertEqual(r["pairs"], 1147)
        self.assertGreater(r["skew_fallbacks"], 0)
        self.assertGreater(r["replay_scans"], 1)

    def test_compact_hot_count(self):
        left = [("hot", "L"+str(i)) for i in range(61)]
        right = [("hot", "R"+str(i)) for i in range(79)]
        self.inputs(left,right)
        r = self.join()
        self.assertEqual(r["pairs"], sum(sqlite_pairs(left,right).values()))
        self.assertEqual(r["hash_probes"],79)
        self.assertEqual(r["build_chunks"],1)
        self.assertEqual(r["folded_build_rows"],60)
        self.assertEqual(r["match_additions"],79)

    def test_count_multiple_chunks_in_same_partition(self):
        left = [(i % 75, str(i)) for i in range(313)]
        right = [(i % 119, str(i)) for i in range(419)]
        self.inputs(left,right)
        r = self.join("--max-depth",1,"--fanout",2)
        self.assertEqual(r["pairs"],sum(sqlite_pairs(left,right).values()))
        self.assertGreater(r["replay_scans"],2)

    def test_mixed_randomized(self):
        keys = [None, "", "x|x", "a\x00b", "a\nb", "7", 7, 0, -(2**63), 2**63-1, "🍎"]
        for seed in (719, 2809, 71616):
            rng = random.Random(seed)
            left = [(rng.choice(keys), str(rng.randrange(3))) for _ in range(67)]
            right = [(rng.choice(keys), str(rng.randrange(4))) for _ in range(51)]
            streamed = self.diff(left, right)
            self.assertEqual(self.join()["pairs"], streamed["pairs"])
        self.diff([("x", "s")]*40, [("x", "r")]*31, "--max-depth", 1)

    def test_empty_and_disjoint(self):
        for a,b in [([],[]), ([(1,"a")],[]),([],[("", "b")]), ([(7,"a")],[("7","b")]),
                    ([(None,"a")],[(None,"b")])]:
            self.diff(a,b)

    def test_fd_and_large_input(self):
        left = [(i % 511, f"L{i}") for i in range(3700)]
        right = [(i % 511, f"R{i}") for i in range(1800)]
        self.inputs(left,right)
        report = self.join("--fanout", 16, limit=lambda: resource.setrlimit(resource.RLIMIT_NOFILE,(12,12)))
        self.assertEqual(report["pairs"], sum(sqlite_pairs(left,right).values()))
        self.assertGreater(report["split_passes"],1)
        self.assertGreater((self.left.stat().st_size + self.right.stat().st_size)/report["budget_bytes"],100)
        print("pressure", json.dumps(report,sort_keys=True), flush=True)

    def test_invalid_frame_after_valid_buffer(self):
        self.inputs([(7,"ok")]*25, [])
        self.output.write_bytes(b"previous")
        prefix = self.left.read_bytes()
        for suffix in [b"\x00", struct.pack(">I",2**32-1), b"\x00\x00\x00\x05xyz",
                       bytes.fromhex("000000060000000102ff"),bytes.fromhex("000000050000000103")]:
            self.left.write_bytes(prefix + suffix)
            self.join("--output", self.output, ok=False)
            self.assertEqual(self.output.read_bytes(), b"previous")
            self.assertEqual(sorted(p.name for p in self.base.iterdir()), ["left","pairs","right","spill"])

    def test_full_output_filesystem(self):
        self.inputs([(1,"a")]*31,[(1,"b")]*37)
        self.output.write_bytes(b"previous")
        self.join("--output",self.output,ok=False,
                  limit=lambda: resource.setrlimit(resource.RLIMIT_FSIZE,(2048,2048)))
        self.assertEqual(self.output.read_bytes(), b"previous")
        self.assertEqual(sorted(p.name for p in self.base.iterdir()), ["left","pairs","right","spill"])

    def test_explicit_tmp_overrides_invalid_environment(self):
        self.inputs([("k","left")], [("k","right")])
        child = subprocess.run([str(EXE), self.left, self.right, "--tmp", self.spill],
                               capture_output=True, env={**os.environ, "TMPDIR": str(self.base/"absent")})
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertEqual(json.loads(child.stdout)["pairs"], 1)
        self.assertEqual(list(self.spill.iterdir()), [])

    def test_cancel_incomplete_fifo(self):
        os.mkfifo(self.left)
        self.right.touch()
        self.output.write_bytes(b"prior")
        for partial in [bytes(2), struct.pack(">I", 90) + b"partial"]:
            with subprocess.Popen([str(EXE), self.left, self.right, "--tmp", self.spill,
                                   "--output", self.output], stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE) as child:
                with self.left.open("wb", buffering=0) as writer:
                    writer.write(partial)
                    time.sleep(.05)
                    child.send_signal(signal.SIGTERM)
                    try:
                        child.wait(timeout=1.0)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        self.fail("reader still waited for the open FIFO writer")
                    self.assertNotEqual(child.returncode, 0)
                    self.assertEqual(self.output.read_bytes(), b"prior")
                    self.assertEqual(list(self.spill.iterdir()), [])
                    self.assertFalse(list(self.base.glob(".bucketjoin-output-*")))

    def test_wrong_budget_and_source_alias(self):
        self.inputs([(1,"ok")], [])
        original = self.left.read_bytes()
        self.join("--budget", 145, ok=False)
        self.join("--output", self.left, ok=False)
        self.assertEqual(self.left.read_bytes(), original)

    def test_codec_roundtrip(self):
        left = [(None, "缺"), ("x\ny", " 🍎\x00"), (-12,"负"), ("", "")]
        source = self.base / "source"
        source.write_text("".join(json.dumps(x)+"\n" for x in left))
        packed = subprocess.check_output([sys.executable,str(ROOT/"rows.py"),"pack",str(source)])
        self.assertEqual(packed,b"".join(row(*x) for x in left))
        source.write_text('[true,"invalid"]\n')
        self.assertNotEqual(subprocess.run([sys.executable,str(ROOT/"rows.py"),"pack",str(source)],
                                           capture_output=True).returncode,0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
