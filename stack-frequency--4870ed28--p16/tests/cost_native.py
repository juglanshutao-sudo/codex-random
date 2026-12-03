"""Independent native interoperability, bit accounting and closed-form cases."""
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rans import LOW, pack, unpack
from study import review_sample
from run import report


def analysis(raw, bits=12):
    frame = pack(raw, bits)
    costs = report(frame, 0, 0)["cost"]
    assert sum(costs["wire_bits"].values()) == len(frame) * 8 == costs["frame_bits"]
    return costs


class Costs(unittest.TestCase):
    def test_exact_and_skewed_information(self):
        empty = analysis(b"")
        self.assertIsNone(empty["empirical_bits_per_symbol"])
        self.assertEqual(empty["frame_bits"], 224)
        self.assertEqual(empty["effective_coder_bits"], 0)
        one = analysis(b"X" * 37)
        self.assertEqual(one["empirical_zero_order_bits"], 0)
        self.assertEqual(one["model_ideal_bits"], 0)
        self.assertEqual(one["frame_bits"], 248)
        half = analysis(b"AB" * 12, 1)
        self.assertEqual(half["empirical_zero_order_bits"], 24)
        self.assertEqual(half["model_ideal_bits"], 24)
        self.assertEqual(half["model_excess_bits"], 0)
        skew = analysis(b"A" * 15 + b"B", 1)
        self.assertEqual(skew["model_ideal_bits"], 16)
        self.assertAlmostEqual(skew["empirical_zero_order_bits"], 64-15*math.log2(15))
        self.assertGreater(skew["model_excess_bits"], 10)

    def test_independent_review_measurements(self):
        for p, frame_bytes, side_bytes, ideal in (
            (3,210,164,1315.0000), (5,177,131,1052.1046),
            (9,172,126,1011.4521), (15,172,126,1010.3538),
        ):
            value = analysis(review_sample,p)
            self.assertEqual(value["frame_bits"], 8*frame_bytes)
            self.assertEqual(value["wire_bits"]["side"], 8*side_bytes)
            self.assertAlmostEqual(value["model_ideal_bits"], ideal, places=4)

    def test_state_has_fractional_information(self):
        value = analysis(b"ABCABCABC", 2)
        self.assertEqual(value["wire_bits"]["side"], 8)
        self.assertEqual(value["wire_bits"]["decoder_initial_state"], 32)
        growth = math.log2(1073741980 / LOW)
        self.assertAlmostEqual(value["state_growth_bits"], growth)
        self.assertAlmostEqual(value["effective_coder_bits"], 8+growth)
        self.assertEqual(value["model_ideal_bits"], 15)


class NativePeer(unittest.TestCase):
    def test_both_directions_and_clean_failure(self):
        cc = shutil.which("cc")
        self.assertIsNotNone(cc, "C99 compiler required for the native verification")
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            binary = Path(folder) / "native"
            subprocess.run([cc, "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                            str(ROOT / "tests/native.c"), "-o", binary], check=True)
            def peer(operation, data):
                return subprocess.run([binary, operation], input=data, capture_output=True)
            for sample in (b"", bytes(range(256))*9, (ROOT / "examples/shift.txt").read_bytes(),
                           (ROOT / "rans.py").read_bytes()):
                for bits in (8,12,15):
                    decoded = peer("read", pack(sample, bits))
                    self.assertEqual(decoded.returncode, 0, decoded.stderr)
                    self.assertEqual(decoded.stdout, sample)
            sample = bytes(27) + bytes([47,255,11,0])*5
            path = Path(folder) / "custom.rns"
            foreign = peer("emit", sample)
            self.assertEqual(foreign.returncode, 0, foreign.stderr)
            frame = foreign.stdout
            path.write_bytes(frame)
            self.assertEqual(unpack(frame), sample)
            proof = report(frame, 0, len(sample), "encode")
            double = sum(len(r["emit"]) == 4 for r in proof["transitions"])
            self.assertEqual(double, 34)
            cost = proof["cost"]
            independent_ideal = (sample.count(0) + sample.count(11))*15
            independent_ideal += sample.count(47)*(15-math.log2(19))
            independent_ideal += sample.count(255)*(15-math.log2(32747))
            self.assertAlmostEqual(cost["model_ideal_bits"], independent_ideal)
            print("Python -> C: 4 files x 3 precisions; C -> Python: decoded 47 bytes,",
                  double, "double refills; foreign I =", round(independent_ideal,6))
            def cli(*args):
                return subprocess.run([sys.executable, "-B", str(ROOT/"run.py"), *args],
                                      text=True, capture_output=True)
            self.assertEqual(json.loads(cli("cost",path).stdout), cost)
            bad = bytearray(frame)
            bad[-8] ^= 1
            bad[-4:] = struct.pack("<I", zlib.crc32(bad[:-4]))
            path.write_bytes(bad)
            for args in (("cost",path),("trace",path,"--start","48","--direction","encode")):
                result = cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn("content CRC32", result.stderr)
                self.assertEqual(result.stdout, "")
            self.assertEqual(peer("read", bad).returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
