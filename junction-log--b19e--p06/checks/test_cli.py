"""End-to-end verification, including pre-existing outputs on failure."""
import csv
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "junction_log.py"), *map(str, args)],
        capture_output=True, text=True, encoding="utf-8", check=False,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )


class JunctionCLI(unittest.TestCase):
    def test_published_example_and_negative_voltage(self):
        for mv, cold, temp in ((24.904, 25, 623.5), (1.1, 23, 50), (-1.48415, 0, -38.8344)):
            result = run("reading", mv, cold)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertAlmostEqual(json.loads(result.stdout)["hot_c"], temp, delta=0.1)

    def test_signed_exponents_and_empty_scalar_anchor(self):
        result = run("reading", "-1e-3", 25, "--anchor-c", "-2e-2")
        self.assertEqual(result.returncode, 0, result.stderr)
        row = json.loads(result.stdout)
        self.assertAlmostEqual(row["anchor_delta_c"], row["hot_c"] + 0.02)
        self.assertEqual(run("reading", 0, 0, "--anchor-c", " ", "--tolerance-c", 0.1).returncode, 2)
        self.assertEqual(run("reading", 0, 0, "--unknown-flag").returncode, 2)

    def test_bounds_agree_with_monotone_corners(self):
        result = run("bounds", 24.904, 25, "--voltage-error-mv", 0.01, "--cold-error-c", 0.5)
        self.assertEqual(result.returncode, 0, result.stderr)
        bounds = json.loads(result.stdout)
        corners = [json.loads(run("reading", v, c).stdout)["hot_c"]
                   for v in (24.894, 24.914) for c in (24.5, 25.5)]
        self.assertAlmostEqual(bounds["lower"]["hot_c"], min(corners))
        self.assertAlmostEqual(bounds["upper"]["hot_c"], max(corners))
        at_edge = run("bounds", 0, 1372, "--voltage-error-mv", 0, "--cold-error-c", 1)
        self.assertEqual(at_edge.returncode, 1)
        self.assertEqual(json.loads(at_edge.stdout)["upper"]["status"], "cold_out_of_range")

    def test_table_and_endpoints(self):
        table = run("table")
        self.assertEqual(table.returncode, 0, table.stderr)
        rows = list(csv.DictReader(io.StringIO(table.stdout)))
        self.assertEqual(len(rows), 1643)
        for row in (rows[0], rows[-1]):
            result = run("reading", row["ice_reference_mv"], 0)
            self.assertEqual(json.loads(result.stdout)["hot_c"], float(row["temperature_c"]))
        self.assertEqual(run("table", "--step", 0).returncode, 2)

    def test_mixed_logger_preserves_input_and_reports_flags(self):
        source = ROOT / "examples" / "logger.csv"
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "audit.csv"
            result = run("convert", source, output, "--tolerance-c", 0.1)
            self.assertEqual(result.returncode, 1)
            with source.open(newline="") as inp, output.open(newline="") as out:
                original = list(csv.DictReader(inp))
                audited = list(csv.DictReader(out))
            self.assertEqual([{k: r[k] for k in original[0]} for r in audited], original)
            self.assertEqual([r["status"] for r in audited], ["ok"] * 4 + [
                "cold_out_of_range", "invalid_voltage", "emf_out_of_range", "anchor_mismatch",
            ])
            self.assertEqual(audited[6]["hot_c"], "")
            self.assertTrue(audited[6]["compensated_mv"])
            self.assertEqual(float(audited[-1]["anchor_delta_c"]), -1)

    def test_csv_quotes_line_breaks_and_bom(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = (Path(folder) / n for n in ("in.csv", "out.csv"))
            source.write_bytes('\ufeffcold_c,measured_mv,note\r\n20,0,"a,\r\nb\rc"\r\n'.encode())
            result = run("convert", source, target)
            self.assertEqual(result.returncode, 0, result.stderr)
            with target.open(newline="") as f:
                row = next(csv.DictReader(f))
            self.assertEqual(row["note"], "a,\r\nb\rc")
            self.assertEqual(float(row["hot_c"]), 20)

    def test_failed_batch_is_atomic_and_diagnostics_have_lines(self):
        header = "measured_mv,cold_c\n"
        for bad, message in (
            (header + "0,20\n2,30,extra\n", "line 3"),
            (header + '0,20\n"unfinished,2', "line 3"),
            (header, "no data"),
            ("cold_c,cold_c\n0,0", "duplicate"),
            ("measured_mv,cold_c,status\n0,20,ok", "already exist"),
        ):
            with self.subTest(message=message), tempfile.TemporaryDirectory() as folder:
                source, target = (Path(folder) / n for n in ("in.csv", "out.csv"))
                source.write_text(bad)
                target.write_bytes(b"previous run\n")
                result = run("convert", source, target)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)
                self.assertEqual(target.read_bytes(), b"previous run\n")
                self.assertEqual(len(list(Path(folder).iterdir())), 2)

    def test_reject_alias_and_allow_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            source, alias, output = (Path(folder) / n for n in ("in", "alias", "out"))
            source.write_text("measured_mv,cold_c\n0,30\n")
            os.link(source, alias)
            self.assertEqual(run("convert", source, alias).returncode, 2)
            self.assertEqual(run("convert", source, output).returncode, 0)
            before = output.read_bytes()
            self.assertEqual(run("convert", source, output).returncode, 0)
            self.assertEqual(output.read_bytes(), before)

    def test_flagged_inputs_keep_available_intermediates(self):
        for mv, cold, status in (("nan", 20, "invalid_voltage"), ("1", "inf", "invalid_cold"),
                                 (60, 0, "emf_out_of_range"), (0, -271, "cold_out_of_range")):
            result = run("reading", mv, cold)
            self.assertEqual(result.returncode, 1)
            audit = json.loads(result.stdout)
            self.assertEqual(audit["status"], status)
            self.assertIsNone(audit["hot_c"])
        invalid = run("reading", 0, 20, "--anchor-c", "nan")
        self.assertEqual(json.loads(invalid.stdout)["hot_c"], 20)
        self.assertEqual(json.loads(invalid.stdout)["status"], "invalid_anchor")


if __name__ == "__main__":
    unittest.main()
