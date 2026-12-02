import gzip
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

import gradient_card as gc

ROOT = Path(__file__).resolve().parents[1]


def inspect(bvals, bvecs, n, low_b=50, tol=.01, span=100):
    return gc.audit([bvals.split()], [row.split() for row in bvecs.splitlines()], n, low_b, tol, span)


class Gradients(unittest.TestCase):
    def test_public_pair_from_acquisition_header(self):
        base = ROOT / "samples/openneuro"
        result = gc.audit(gc.read_table(base/"run.bval"), gc.read_table(base/"run.bvec"), 31, 50, .01, 100)
        self.assertEqual(result["issues"], [])
        self.assertEqual([s["volumes"] for s in result["shells"]], [[1], list(range(2, 32))])
        self.assertEqual(result["volumes"][1]["vector"], [-.203553, .520248, -.829402])

    def test_lengths_avoid_misleading_joint_labels(self):
        r = inspect("1 2 3", "0 1\n0 1 2\n0 1 2", 3)
        self.assertEqual(r["issues"], [dict(code="column_count", table="bvec", row=1, expected=3, found=2)])
        self.assertFalse(r["aligned"])
        self.assertEqual((r["volumes"], r["shells"]), ([], []))

    def test_transposed_and_empty(self):
        r = inspect("0 100 200 300", "0 0 0\n1 0 0\n0 1 0\n0 0 1", 4)
        self.assertEqual(r["issues"][0], dict(code="row_count", table="bvec", expected=3, found=4))
        self.assertFalse(gc.audit([], [], 1, 0, 0, 0)["aligned"])

    def test_exact_low_b_and_norm_edges(self):
        r = inspect("0 50 50 51 100 100", "1 0.01 0.5 0.99 1.01 1.011\n0 0 0 0 0 0\n0 0 0 0 0 0", 6)
        self.assertEqual([(v["code"], v["volume"]) for v in r["issues"]],
                         [("low_b_vector", 3), ("weighted_vector", 6)])

    def test_shell_span_is_inclusive_order_independent_and_nonchaining(self):
        r = inspect("1180 0 1100 1000 1050", "1 0 1 1 1\n0 0 0 0 0\n0 0 0 0 0", 5)
        self.assertEqual([s["volumes"] for s in r["shells"]], [[2], [3, 4, 5], [1]])

    def test_bad_tokens_keep_column_positions_and_leave_valid_b_in_shell(self):
        r = inspect("oops 900 -2", "1 nan 0\n0 inf 0\n0 .1 0", 3)
        self.assertEqual([i["code"] for i in r["issues"]],
                         ["invalid_number", "invalid_number", "invalid_number", "negative_b"])
        self.assertEqual(r["shells"][0]["volumes"], [2])
        self.assertEqual(r["volumes"][1]["norm"], None)
        json.dumps(r, allow_nan=False)

    def test_table_number_grammar(self):
        r = inspect("0 1_000 1e3", "0 1 +1.0E0\n0 0 -.0\n0 0 .0", 3)
        self.assertEqual(r["issues"], [{"code": "invalid_number", "volume": 2, "field": "b", "token": "1_000"}])
        self.assertEqual(r["volumes"][2]["norm"], 1)

    def test_bad_deflate_stream_has_input_error_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / "bad.nii.gz"
            image.write_bytes(bytes.fromhex("1f8b0800000000000003") + b"\xff"*1024)
            base = ROOT / "samples/openneuro"
            proc = subprocess.run([sys.executable, "-B", str(ROOT/"gradient_card.py"),
                                   str(base/"run.bval"), str(base/"run.bvec"), "--image", str(image)],
                                  capture_output=True, text=True)
            self.assertEqual((proc.returncode, proc.stdout), (2, ""))
            self.assertNotIn("Traceback", proc.stderr)

    def test_targets_keep_ambiguous_and_unmatched_volumes_visible(self):
        rows = [["0", "980", "1020", "1100", "1400", "1990"]]
        axes = [["0", "1", "1", "1", "1", "1"], ["0"]*6, ["0"]*6]
        r = gc.audit(rows, axes, 6, 50, .01, 100, [2000, 1000, 1200], 100)
        self.assertEqual([m["volumes"] for m in r["target_matches"]], [[2, 3], [], [6]])
        self.assertEqual(r["issues"], [
            {"code": "ambiguous_target", "volume": 4, "b": 1100, "candidates": [1000, 1200]},
            {"code": "outside_targets", "volume": 5, "b": 1400, "candidates": []},
            {"code": "target_without_unique_match", "target": 1200}])
        self.assertEqual(sum(s["count"] for s in r["shells"]), 6)

    def test_targets_reject_invalid_parameters_and_preserve_shape_gate(self):
        for targets, tolerance in (([], 5), ([1000,1000], 5), ([50], 5), ([float("inf")], 5),
                                   ([1000], float("nan")), ([1000], -1)):
            with self.assertRaises(ValueError):
                gc.audit([], [], 1, 50, .01, 100, targets, tolerance)
        self.assertIsNone(gc.audit([], [], 1, 50, .01, 100, [1000], 50)["target_matches"])

    def test_public_sample_nominal_missing_shell_and_source_fingerprint(self):
        base = ROOT/"samples/openneuro"
        args = [sys.executable, "-B", str(ROOT/"gradient_card.py"),
                str(base/"run.bval"), str(base/"run.bvec"), "--volumes","31","--targets","1000","2000","--json"]
        proc = subprocess.run(args, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        report = json.loads(proc.stdout)
        self.assertEqual(report["issues"], [{"code": "target_without_unique_match", "target": 2000}])
        self.assertEqual(report["sources"]["bval"]["sha256"],
                         "a55cd069a34d5ee439afd07563f503b709cf9bc5c6b559f4428fde80b2c5fca2")
        self.assertEqual(report["sources"]["count"], {"kind": "declared", "volumes": 31})

    def test_huge_norm_stays_serializable(self):
        r = inspect("999", "1.7e308\n1.7e308\n1.7e308", 1)
        self.assertEqual(r["issues"][0]["code"], "norm_overflow")
        json.dumps(r, allow_nan=False)

    def test_header_formats_endian_compression_and_dimension(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "image"
            for size in (348, 540):
                for order in ("<", ">"):
                    for nd, n in ((3, 1), (4, 14)):
                        header = bytearray(size)
                        struct.pack_into(order + "i", header, 0, size)
                        if size == 348:
                            header[344:348] = b"n+1\0"
                            fmt, offset = "8h", 40
                        else:
                            header[4:12] = b"n+2\0\r\n\x1a\n"
                            fmt, offset = "8q", 16
                        struct.pack_into(order + fmt, header, offset, nd, 8, 6, 5, n, 1, 1, 1)
                        for data in (header, gzip.compress(header)):
                            p.write_bytes(data)
                            self.assertEqual(gc.image_volumes(p), n)

    def test_cli_exit_codes_and_input_preservation(self):
        root = ROOT / "samples/faults"
        paths = [root/f"run.{kind}" for kind in ("bval", "bvec")]
        source = [p.read_bytes() for p in paths]
        cmd = [sys.executable, "-B", str(ROOT/"gradient_card.py"), *paths, "--volumes", "8", "--json"]
        report = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(report.returncode, 1)
        self.assertEqual([s["volume"] for s in json.loads(report.stdout)["issues"]], [2, 5, 7, 8])
        for extra in (["--norm-tol", ".5"], ["--shell-span", "nan"], ["--low-b", "-1"]):
            error = subprocess.run(cmd + extra, capture_output=True, text=True)
            self.assertEqual((error.returncode, error.stdout), (2, ""))
        self.assertEqual(source, [p.read_bytes() for p in paths])


if __name__ == "__main__":
    unittest.main()
