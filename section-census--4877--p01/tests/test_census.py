import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "section_census.py"
PROTOCOL = ROOT / "examples/registered.json"
EXAMPLE = ROOT / "examples/hand-section.csv"


def cli(*args):
    return subprocess.run([sys.executable, str(APP), *map(str, args)],
                          capture_output=True, text=True)


class CensusTests(unittest.TestCase):
    def test_geometry(self):
        result = cli("measure", PROTOCOL, EXAMPLE)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = list(csv.DictReader(io.StringIO(result.stdout)))
        counts = {(r["method"], int(r["width"])): int(r["count"]) for r in rows}
        self.assertEqual(counts, {
            ("slab_center", 1): 3, ("slab_touch", 1): 5,
            ("slab_center", 3): 3, ("slab_touch", 3): 5,
            ("slab_center", 8): 4, ("slab_touch", 8): 6,
            ("pair_center", 1): 1, ("pair_center", 2): 2,
            ("pair_center", 5): 3, ("pair_center", 14): 3})

    def test_bad_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            for body, reason in [
                    ("", "no sphere"), ("a,2,4,6,2\na,3,4,6,2\n", "unique"),
                    ("a,3,4,nan,2\n", "finite"), ("a,3,4,6,42\n", "guard"),
                    ("a,3,4,81,2\n", "outside"), ("a,3,4,4,2,7\n", "fields")]:
                path.write_text("id,x,y,z,diameter\n" + body)
                result = cli("measure", PROTOCOL, path)
                self.assertEqual(result.returncode, 2)
                self.assertIn(reason, result.stderr)
                self.assertFalse(result.stdout)

    def test_protocol_validation(self):
        base = json.loads(PROTOCOL.read_text())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.json"
            for field, value in [("box", -1), ("frame", 80), ("gaps", [40]),
                                 ("reference_z", 1), ("diameters", [1, 1, 5]),
                                 ("replicates", 1), ("population", True), ("first_seed", -2),
                                 ("probabilities", [0.1, 0.2, 0.3])]:
                path.write_text(json.dumps(dict(base, **{field: value})))
                result = cli("measure", path, EXAMPLE)
                self.assertEqual(result.returncode, 2, field)

    def test_repeated_experiment(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = dict(json.loads(PROTOCOL.read_text()), replicates=4)
            config = folder / "config.json"
            config.write_text(json.dumps(source))
            for name in ["a", "b"]:
                result = cli("run", config, "--out", folder / name)
                self.assertIn(result.returncode, [0, 1], result.stderr)
            for name in ["protocol.json", "raw.csv", "checks.csv", "summary.csv"]:
                self.assertEqual((folder / "a" / name).read_bytes(),
                                 (folder / "b" / name).read_bytes())
            result = cli("run", config, "--out", folder / "a")
            self.assertEqual(result.returncode, 2)
            self.assertIn("already exists", result.stderr)


if __name__ == "__main__":
    unittest.main()
