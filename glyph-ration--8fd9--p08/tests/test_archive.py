"""Exercise the public CLI with old proofs, corrupt transfers and version-2 proofs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def invoke(*args):
    return subprocess.run([sys.executable, "-B", ROOT / "glyph_ration.py", *args],
                          capture_output=True, text=True, encoding="utf-8")


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.proof = self.dir / "proof.json"
        self.out = self.dir / "out.pbm"
        self.out.write_bytes(b"prior output")
        self.make("panel", self.proof)

    def make(self, example, path, size="64x32"):
        result = invoke("check", ROOT/"examples/5x7.bdf", ROOT/f"examples/{example}.txt",
                        "--size", size, "--out", path)
        self.assertEqual(result.returncode, 0, result.stderr)

    def write(self, data):
        self.proof.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def rejected(self, message):
        result = invoke("show", self.proof, "--pbm", self.out)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn(message, result.stderr)
        self.assertEqual(self.out.read_bytes(), b"prior output")

    def test_checksum_detects_corrupt_pixel_and_source_name(self):
        original = self.proof.read_bytes()
        for field in ("rows_hex", "sources"):
            data = json.loads(original)
            if field == "rows_hex":
                row = bytearray.fromhex(data[field][0])
                row[0] ^= 0x80
                data[field][0] = row.hex()
            else:
                data[field]["bdf"][0] = "wrong.bdf"
            self.write(data)
            self.rejected("SHA-256")

    def test_rehashed_impossible_logical_data(self):
        data = json.loads(self.proof.read_bytes())
        data["covered"] = data["chars"]+1
        del data["proof_sha256"]
        canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        data["proof_sha256"] = hashlib.sha256(canonical.encode()).hexdigest()
        self.write(data)
        self.rejected("covered")

    def test_old_reports_preserve_pixels_and_reject_bad_metadata(self):
        source = ROOT/"evidence/panel.json"
        good = invoke("show", source, "--pbm", self.dir/"old.pbm")
        self.assertEqual(good.returncode, 0)
        self.assertIn("旧版", good.stderr)
        self.assertEqual((self.dir/"old.pbm").read_bytes(), (ROOT/"evidence/panel.pbm").read_bytes())
        data = json.loads(source.read_bytes())
        data["missing"] = {}
        self.write(data)
        self.rejected("缺字计数")

    def test_missing_or_downgraded_digest(self):
        original = json.loads(self.proof.read_bytes())
        self.write({**original, "format": "glyph-ration/1"})
        self.rejected("版本")
        del original["proof_sha256"]
        self.write(original)
        self.rejected("SHA-256")

    def test_diff_compares_actual_pixels_and_strict_regression(self):
        after = self.dir/"after.json"
        self.make("panel-fixed", after)
        before_bits = (ROOT/"evidence/panel.pbm").read_bytes().split(b"\n", 2)[2]
        after_bits = (ROOT/"evidence/fixed.pbm").read_bytes().split(b"\n", 2)[2]
        xor = bytes(a^b for a, b in zip(before_bits, after_bits))
        forward = invoke("diff", self.proof, after, "--pbm", self.out, "--strict")
        self.assertEqual(forward.returncode, 0)
        self.assertIn("变化 178 px（点亮 +102，熄灭 −76）", forward.stdout)
        self.assertIn("[0, 14, 64, 28]", forward.stdout)
        self.assertEqual(self.out.read_bytes(), b"P4\n64 32\n"+xor)
        reverse = invoke("diff", after, self.proof, "--strict")
        self.assertEqual(reverse.returncode, 3)
        self.assertIn("L4 裁切 0 → 82", reverse.stdout)
        self.assertIn("U+6001  0 → 1", reverse.stdout)
        same = invoke("diff", after, after, "--strict", "--pbm", self.out)
        self.assertEqual(same.returncode, 0)
        self.assertEqual(self.out.read_bytes(), b"P4\n64 32\n"+bytes(256))

    def test_diff_failure_keeps_destination_and_inputs(self):
        after = self.dir/"after.json"
        self.make("panel", after, "63x32")
        for other in [after, self.dir/"absent", self.out]:
            result = invoke("diff", self.proof, other, "--pbm", self.out)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(self.out.read_bytes(), b"prior output")
        before = self.proof.read_bytes()
        self.assertEqual(invoke("diff", self.proof, self.proof, "--pbm", self.proof).returncode, 2)
        self.assertEqual(self.proof.read_bytes(), before)

    def test_non_byte_aligned_edge_pixel(self):
        # Single glyph A in the 9th screen column; unrelated padding must stay zero.
        for label, x in (("a", 100), ("b", 8)):
            copy = self.dir/"copy.txt"
            copy.write_text("A")
            result = invoke("check", ROOT/"examples/5x7.bdf", copy, "--size", "9x7",
                            "--x", str(x), "--out", self.dir/f"{label}.json")
            self.assertEqual(result.returncode, 0)
        a, b = self.dir/"a.json", self.dir/"b.json"
        result = invoke("diff", a, b, "--pbm", self.out)
        self.assertEqual(result.returncode, 0)
        raw = self.out.read_bytes().split(b"\n", 2)[2]
        points = [(x, y) for y in range(7) for x in range(16)
                  if raw[y*2+x//8] & (128 >> (x%8))]
        self.assertEqual({x for x, _ in points}, {8})
        box = [8, min(y for _,y in points), 9, max(y for _,y in points)+1]
        self.assertIn(str(box), result.stdout)
