import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from dominant_slot import open_input

HERE = Path(__file__).parent


class Replay(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "only-file.json"

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(HERE / "dominant_slot.py"), *args],
                              capture_output=True, text=True)

    def test_archived_v1_log_as_only_cli_input(self):
        self.path.write_bytes((HERE / "evidence/replay.json").read_bytes())
        result = self.run_cli(self.path)
        self.assertEqual(result.returncode, 0)
        self.assertIn("4 rounds, drained", result.stderr)
        self.assertEqual(result.stdout, (HERE / "evidence/classroom.txt").read_text())

    def test_new_tied_log_round_trip(self):
        first = self.run_cli(HERE / "examples/tie.json", "--format", "json")
        self.path.write_text(first.stdout)
        result = self.run_cli(self.path, "--format", "json")
        self.assertEqual(result.returncode, 0)
        self.assertIn("1 rounds, tie", result.stderr)
        self.assertEqual(result.stdout, first.stdout)

    def test_corruption_detected_at_first_disagreeing_path(self):
        original = json.loads((HERE / "evidence/replay.json").read_text())
        for keys, value in [(("rounds", 0, "ticks", 5, "bus"), 0),
                            (("rounds", 0, "next_open"), 25),
                            (("rounds", 0, "ticks", 0, "bus"), False),
                            (("rounds", 0, "ticks", 0, "drives", "poll"), None),
                            (("attempts", "poll"), 0)]:
            with self.subTest(keys=keys):
                data = copy.deepcopy(original)
                row = data
                for k in keys[:-1]:
                    row = row[k]
                row[keys[-1]] = value
                self.path.write_text(json.dumps(data))
                result = self.run_cli(self.path)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn(str(keys[-1]), result.stderr)

    def test_duplicate_fields_fail_before_any_output(self):
        for text, key in [((HERE / "examples/duplicate-id.invalid.json").read_text(), "id"),
                          ('{"frames":[],"tail_ticks":2,"tail_ticks":0}', "tail_ticks"),
                          ('{"schema":1,"schema":2}', "schema")]:
            self.path.write_text(text)
            result = self.run_cli(self.path)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertIn(f"duplicate JSON field {key!r}", result.stderr)

    def test_incompatible_replay(self):
        for data in [{"schema": True}, {"schema": 2}, {"schema":1,"frames":{}},
                     {"schema":1,"frames":[{}]}, {"schema":1,"tail_ticks":1,"frames":[]}]:
            self.path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                open_input(self.path)
