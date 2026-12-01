import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class EndToEnd(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(Path(__file__).with_name("spheres.py")), *map(str, args)],
                              capture_output=True, text=True, check=False)

    def test_known_raw_and_clipped(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "profiles.csv"
            path.write_text("profile_radius\n1.1\n2\n1.5\n")
            cmd = self.run_cli("infer", path, "--small", 1, "--large", 2)
            self.assertEqual(cmd.returncode, 0, cmd.stderr)
            result = json.loads(cmd.stdout)
            self.assertEqual(result["tail_count"], 3)
            self.assertGreater(result["dual_raw"], 1)
            self.assertEqual(result["dual"], 1)
            self.assertEqual(result["naive"], 1)

    def test_invalid_radius_row(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            path.write_text("profile_radius\nnan\n")
            cmd = self.run_cli("infer", path, "--small", 1, "--large", 2)
            self.assertNotEqual(cmd.returncode, 0)
            self.assertIn("row 2", cmd.stderr)

    def test_replay_and_endpoints(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "sim.csv"
            args = ["simulate", "--small", 1, "--large", 2, "--fraction", 0,
                    "--n", 190, "--seed", 17, "--out", path]
            gen = self.run_cli(*args)
            self.assertEqual(gen.returncode, 0, gen.stderr)
            self.assertGreater(json.loads(gen.stdout)["attempts"], 190)
            first = path.read_bytes()
            again = self.run_cli(*args)
            self.assertEqual(again.returncode, 0, again.stderr)
            self.assertEqual(first, path.read_bytes())
            with path.open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 190)
            result = self.run_cli("infer", path, "--small", 1, "--large", 2)
            self.assertEqual(json.loads(result.stdout)["dual"], 0)

    def test_equal_radii_are_unidentifiable(self):
        result = self.run_cli("simulate", "--small", 1, "--large", 1, "--fraction", .3,
                              "--seed", 0, "--n", 1, "--out", "unused.csv")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("small < large", result.stderr)


if __name__ == "__main__":
    unittest.main()
