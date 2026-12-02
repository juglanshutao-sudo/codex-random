import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-m", "borrow_lens", *map(str, args)], cwd=ROOT,
                          input=stdin, capture_output=True, text=True,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, timeout=20)


class CLITests(unittest.TestCase):
    def test_custom_input_save_reopen_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory / "my.own"
            source.write_text("owner parcel\nowner inbox\nentry begin\nbegin:\nnew parcel\n"
                              "move inbox <- parcel\nuse parcel\nreturn\n")
            result = cli("analyze", source, "--format", "json", "--output", directory / "report.json",
                         "--dot", directory / "graph.dot", "--witness-dir", directory / "witnesses")
            self.assertEqual(result.returncode, 1, result.stderr)
            report = json.loads((directory / "report.json").read_text())
            self.assertEqual(report["status"], "witnessed_error")
            self.assertIn("digraph BorrowLens", (directory / "graph.dot").read_text())
            rerun = cli("replay", source, directory / "witnesses" / "W001.json", "--format", "json")
            self.assertEqual(rerun.returncode, 0, rerun.stderr)
            self.assertTrue(json.loads(rerun.stdout)["verified"])
            # File edits invalidate a certificate rather than silently reusing it.
            source.write_text(source.read_text() + "# edited\n")
            changed = cli("replay", source, directory / "witnesses" / "W001.json")
            self.assertEqual(changed.returncode, 2)
            self.assertIn("hash differs", changed.stderr)

    def test_stdin_and_budget_json(self):
        text = "entry start\nstart:\njump loop\nloop:\nreturn\n"
        result = cli("analyze", "-", "--max-steps", "1", "--format", "json", stdin=text)
        self.assertEqual(result.returncode, 3)
        self.assertEqual(json.loads(result.stdout)["status"], "inconclusive")

    def test_parse_missing_file_and_invalid_input_errors(self):
        for args in [("analyze", "missing-file.own"),
                     ("analyze", "examples/may_only.own", "--input", "moved_path=maybe"),
                     ("analyze", "examples/may_only.own", "--input", "moved_path=true", "--input", "moved_path=false")]:
            with self.subTest(args=args):
                result = cli(*args, "--format", "json")
                self.assertEqual(result.returncode, 2)
                self.assertEqual(json.loads(result.stdout)["status"], "input_error")

    def test_existing_output_and_source_are_protected(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "report.json"
            destination.write_text("KEEP")
            blocked = cli("analyze", "examples/last_use.own", "--output", destination)
            self.assertEqual(blocked.returncode, 2)
            self.assertEqual(destination.read_text(), "KEEP")
            accepted = cli("analyze", "examples/last_use.own", "--output", destination, "--force")
            self.assertEqual(accepted.returncode, 0)
            source = Path(tmp) / "source.own"
            original = "entry s\ns:\nreturn\n"
            source.write_text(original)
            blocked = cli("analyze", source, "--output", source, "--force")
            self.assertEqual(blocked.returncode, 2)
            self.assertEqual(source.read_text(), original)

    def test_non_utf8_and_malformed_witness_report_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.own"
            path.write_bytes(b"\xff")
            self.assertEqual(cli("analyze", path).returncode, 2)
            path.write_text("not json")
            self.assertEqual(cli("replay", "examples/last_use.own", path).returncode, 2)
            path.write_text("[" * 1500 + "0" + "]" * 1500)
            deep = cli("replay", "examples/last_use.own", path)
            self.assertEqual(deep.returncode, 2)
            self.assertNotIn("Traceback", deep.stderr)

    def test_help_and_version(self):
        self.assertEqual(cli("--help").returncode, 0)
        self.assertEqual(cli("--version").stdout.strip(), "1.1.0")

    def test_why_live_export_focus_reopen_and_witness_separation(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory / "mine.own"
            source.write_text("owner x\nref r\nentry s\ns:\nnew x\nborrow r = &x\nwrite x\n"
                              "jump again\nagain:\nuse r\nreturn\n")
            result = cli("analyze", source, "--format", "json", "--output", directory / "report.json",
                         "--dot", directory / "why.dot", "--dot-focus", "D001", "--witness-dir", directory / "w")
            self.assertEqual(result.returncode, 1, result.stderr)
            report = json.loads((directory / "report.json").read_text())
            why = report["static"]["diagnostics"][0]["why_live"]
            self.assertEqual(why["node_path"], [2, 3, 4])
            self.assertEqual(why["source_sha256"], report["source"]["sha256"])
            graph = (directory / "why.dot").read_text()
            self.assertIn("style=dashed", graph)
            self.assertIn("why-live D001", graph)
            self.assertIn("NOT execution", graph)
            self.assertIn("next use for D001", graph)
            path_only = directory / "explanation.json"
            path_only.write_text(json.dumps(why))
            self.assertEqual(cli("replay", source, path_only).returncode, 2)
            self.assertEqual(cli("replay", source, directory / "w/W001.json").returncode, 0)

    def test_dot_focus_errors_do_not_write_an_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "out.dot"
            for source, options in [("examples/loop_conflict.own", ["--dot-focus", "D999", "--dot", destination]),
                                    ("examples/loop_conflict.own", ["--dot-focus", "D001"]),
                                    ("examples/move_error.own", ["--dot-focus", "D001", "--dot", destination])]:
                with self.subTest(options=options):
                    result = cli("analyze", source, *options)
                    self.assertEqual(result.returncode, 2)
                    self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
