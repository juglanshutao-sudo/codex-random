import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "folio.py"
FIXTURE = ROOT / "examples/tournier.mrc"
REAL = FIXTURE.read_bytes()
# Independently laid out. Directory is 001, 245, 650; storage is 001, 650, 245.
# 24 + 3*12 + 1 = 61. Field lengths are 2, 14, 6 in directory order.
SYN = (b"00084nam a2200061 i 4500" + b"001000200000245001400008650000600002"
       + b"\x1e1\x1e 0\x1faA\x1e10\x1faCaf\xc3\xa9\x1faXY\x1e\x1d")


class FolioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)

    def run_cli(self, *args, data=None):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                              input=data, capture_output=True)

    def test_real_and_permuted_storage_roundtrip(self):
        p = self.run_cli("decode", "-", "-", data=REAL + SYN)
        self.assertEqual(p.returncode, 0, p.stderr)
        records = [json.loads(r) for r in p.stdout.splitlines()]
        self.assertEqual(len(records), 2)
        self.assertEqual(sum(f["tag"] == "650" for f in records[0]["fields"]), 5)
        self.assertEqual(records[1]["storage_order"], [0, 2, 1])
        self.assertEqual(records[1]["fields"][1]["subfields"], [["a", "Café"], ["a", "XY"]])
        r = self.run_cli("encode", "-", "-", data=p.stdout)
        self.assertEqual((r.returncode, r.stdout), (0, REAL + SYN))

    def test_edit_recalculates_geometry(self):
        p = self.run_cli("decode", "-", "-", data=SYN)
        self.assertEqual(p.returncode, 0, p.stderr)
        rec = json.loads(p.stdout)
        rec["fields"][2]["subfields"][0][1] = "文"
        result = self.run_cli("encode", "-", "-", data=json.dumps(rec).encode())
        self.assertEqual(result.returncode, 0, result.stderr)
        out = result.stdout
        self.assertEqual((int(out[:5]), int(out[12:17])), (86, 61))
        self.assertEqual(out[36:60], b"245001400010650000800002")
        self.assertEqual(out[63:71], b" 0\x1fa\xe6\x96\x87\x1e")

    def test_damage_and_recovery(self):
        bad = bytearray(SYN)
        bad[43:48] = b"00002"  # 245 overlaps 650
        data = REAL + bad + REAL
        p = self.run_cli("inspect", "-", data=data)
        self.assertEqual(p.returncode, 1, p.stderr)
        good, problem, last = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertEqual([good["start"], last["start"]], [0, len(REAL)+len(SYN)])
        self.assertEqual(problem["status"], "damaged")
        self.assertEqual(problem["code"], "field_coverage")
        self.assertTrue(len(REAL) <= problem["offset"] < last["start"])
        self.assertEqual(good["fields"][0]["start"], 349)

    def test_truncation_without_terminator_resyncs(self):
        data = SYN[:-3] + REAL
        p = self.run_cli("inspect", "-", data=data)
        self.assertEqual(p.returncode, 1, p.stderr)
        bad, good = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertEqual(bad["end"], len(SYN)-3)
        self.assertEqual(good["start"], bad["end"])
        end = self.run_cli("inspect", "-", data=REAL[:-12])
        issue = json.loads(end.stdout)
        self.assertEqual((issue["code"], issue["offset"]), ("truncated", len(REAL)-12))

    def test_strict_destination_and_salvage(self):
        dest = self.dir / "review.jsonl"
        dest.write_text("old")
        data = SYN + b"broken bytes" + REAL
        bad = self.run_cli("decode", "-", dest, data=data)
        self.assertEqual(bad.returncode, 1)
        self.assertEqual(dest.read_text(), "old")
        self.assertEqual(self.run_cli("decode", "-", "-", data=data).stdout, b"")
        partial = self.run_cli("decode", "--salvage", "-", dest, data=data)
        self.assertEqual(partial.returncode, 1, partial.stderr)
        self.assertEqual(len(dest.read_text().splitlines()), 2)
        self.assertEqual(json.loads(partial.stderr)["end"], len(SYN)+12)

    def test_schema_controls_and_limits(self):
        p = self.run_cli("decode", "-", "-", data=SYN)
        self.assertEqual(p.returncode, 0, p.stderr)
        for edit in (lambda r: r.update(storage_order=[0, 0, 1]),
                     lambda r: r["fields"][0].update(value="x\x1d"),
                     lambda r: r["fields"][2].update(subfields=[["A", "bad"]]),
                     lambda r: r["fields"][0].update(value="a"*9999),
                     lambda r: r["fields"][0].update(typo="loss"),
                     lambda r: r.update(fields=[])):
            record = json.loads(p.stdout)
            edit(record)
            result = self.run_cli("encode", "-", "-", data=p.stdout+json.dumps(record).encode())
            self.assertEqual((result.returncode, result.stdout), (1, b""))
            self.assertEqual(json.loads(result.stderr)["line"], 2)

    def test_bad_leader_utf8_and_framing_offsets(self):
        # Byte offsets are absolute and the intact trailer must survive each mutation.
        for pos, replacement, code, byte in (
            (0, b"X", "record_length", 0), (9, b" ", "encoding", 9),
            (10, b"1", "field_profile", 10), (20, b"3", "entry_map", 20),
            (12, b"00059", "base_address", 12), (60, b"X", "directory_terminator", 60),
            (27, b"X", "field_length", 27), (36, b"A", "tag", 36),
            (43, b"99999", "field_range", 39), (62, b"!", "field_terminator", 62),
            (69, b"Q", "indicators", 69), (71, b"X", "subfield_start", 71),
            (72, b"A", "subfield_code", 72), (76, b"\xff", "utf8", 76),
            (83, b"_", "record_terminator", 83),
        ):
            with self.subTest(code=code):
                raw = bytearray(SYN)
                raw[pos:pos+len(replacement)] = replacement
                res = self.run_cli("inspect", "-", data=REAL + raw + REAL)
                self.assertEqual(res.returncode, 1, res.stderr)
                first, fault, last = map(json.loads, res.stdout.splitlines())
                self.assertEqual((fault["code"], fault["offset"]), (code, len(REAL)+byte))
                self.assertEqual(last["start"], len(REAL)+len(SYN))

    def test_limits_same_file_and_duplicate_keys(self):
        rec = json.loads(self.run_cli("decode", "-", "-", data=SYN).stdout)
        rec.pop("storage_order")
        rec["fields"] = [{"tag": "001", "value": "x"*9998} for _ in range(10)]
        rejected = self.run_cli("encode", "-", "-", data=json.dumps(rec).encode())
        self.assertIn("99999", json.loads(rejected.stderr)["message"])
        illegal = self.run_cli("encode", "-", "-", data=b'{"fields":[],"fields":[]}')
        self.assertIn("duplicate", json.loads(illegal.stderr)["message"])
        source = self.dir / "own.mrc"
        source.write_bytes(REAL)
        refused = self.run_cli("decode", source, source)
        self.assertEqual(refused.returncode, 2)
        self.assertEqual(source.read_bytes(), REAL)

    def test_terminatorless_damage_diagnostic_stays_in_its_span(self):
        bad, good = map(json.loads, self.run_cli("inspect", "-", data=SYN[:-3] + REAL).stdout.splitlines())
        self.assertLessEqual(bad["offset"], bad["end"])
        self.assertEqual(bad["code"], "truncated")
