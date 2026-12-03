"""Regression for a failed two-report export, exercised both before and during publication."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import degree_slice


class Delivery(unittest.TestCase):
    def test_existing_and_new_csv_survive_late_output_failure(self):
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            dest = Path(tmp)
            for initial in (b"previous report\n", None):
                csv = dest / "report.csv"
                if initial:
                    csv.write_bytes(initial)
                args = ["--daily", "examples/daily.csv", "--lower", "10", "--upper", "20",
                        "--unit", "C", "--csv", str(csv), "--json", str(dest/"absent"/"summary.json")]
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                    degree_slice.main(args)
                self.assertEqual(error.exception.code, 2)
                self.assertEqual(csv.read_bytes() if csv.exists() else None, initial)
                csv.unlink(missing_ok=True)
            self.assertEqual(list(dest.iterdir()), [])

    def test_success_and_injected_second_rename_failure(self):
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            csv, js = (Path(tmp)/n for n in ("report.csv", "report.json"))
            real_replace = os.replace
            def inject(source, target):
                if Path(target).name == js.name:
                    raise OSError("injected second publication failure")
                return real_replace(source, target)
            for previous in (None, b"prior csv"):
                if previous:
                    csv.write_bytes(previous)
                js.write_bytes(b"prior json")
                with patch.object(degree_slice.os, "replace", inject), self.assertRaises(OSError):
                    degree_slice.write_reports([{"x": 2}], {"y": 3}, csv, js)
                self.assertEqual(csv.read_bytes() if csv.exists() else None, previous)
                self.assertEqual(js.read_bytes(), b"prior json")
            degree_slice.write_reports([{"x": 2}], {"y": 3}, csv, js)
            self.assertEqual(csv.read_text().splitlines(), ["x", "2"])
            self.assertEqual(json.loads(js.read_text()), {"y": 3})
