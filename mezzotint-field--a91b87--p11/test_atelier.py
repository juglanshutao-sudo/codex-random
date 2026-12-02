import csv
import hashlib
import math
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

from plate import Plate


class PlateTest(unittest.TestCase):
    def test_rocking_spacing_and_seed(self):
        first = Plate(320, 210, 619)
        centers = np.column_stack(first.centers.nonzero())
        nearest, _ = cKDTree(centers).query(centers, k=2)
        self.assertGreater(nearest[:, 1].min(), first.radius)
        other = Plate(320, 210, 620)
        self.assertFalse(np.array_equal(other.centers, first.centers))
        np.testing.assert_array_equal(first.impression(.6)[0], Plate(320, 210, 619).impression(.6)[0])

    def test_registration_and_wipe(self):
        plate = Plate(241, 300, 14)
        previous, lifted = plate.impression(0)
        for e in (.01, .2, .4, .9, 1., 1.5):
            tone, count = plate.impression(e)
            self.assertTrue(np.all(previous <= tone))
            self.assertGreaterEqual(count, lifted)
            previous, lifted = tone, count
        blank = Plate(241, 300, 14, (0, 0, 0))
        np.testing.assert_array_equal(blank.impression(1.5)[0], plate.impression(0)[0])

    def test_regions_reuse_ground(self):
        a = Plate(300, 216, 99)
        b = Plate(300, 216, 99, (1., 1., 0.))
        np.testing.assert_array_equal(a.impression(0)[0], b.impression(0)[0])
        delta = a.impression(1)[0].astype(int) - b.impression(1)[0].astype(int)
        self.assertTrue(np.all(delta >= 0))
        self.assertGreater(delta[a.region == 2].mean(), 40)
        self.assertLess(delta[a.region == 0].mean(), 2)


class EditionTest(unittest.TestCase):
    def cli(self, folder, *args):
        script = Path(__file__).with_name("atelier.py")
        return subprocess.run([sys.executable, str(script), str(folder), *args],
                              capture_output=True, text=True)

    def test_pull_and_rerun(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "proofs"
            result = self.cli(folder, "--width", "256", "--height", "192",
                              "--region", "shell=0.8", "--steps", "3", "--seed", "0")
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = json.loads((folder / "edition.json").read_text())
            self.assertEqual(manifest["region_gains"]["shell"], .8)
            self.assertEqual(len(manifest["states"]), 3)
            for row in manifest["states"]:
                file = folder / row["file"]
                self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(), row["sha256"])
                with Image.open(file) as im:
                    self.assertEqual(im.size, (256, 192))
            self.assertTrue((folder / "edition.pdf").read_bytes().startswith(b"%PDF"))
            self.assertTrue((folder / "contact-sheet.png").is_file())
            repeated = Path(tmp) / "again"
            self.assertEqual(self.cli(repeated, "--width", "256", "--height", "192",
                                      "--region", "shell=0.8", "--steps", "3", "--seed", "0").returncode, 0)
            for file in folder.iterdir():
                self.assertEqual(file.read_bytes(), (repeated / file.name).read_bytes(), file.name)
            saved = (folder / "edition.json").read_bytes()
            self.assertNotEqual(self.cli(folder).returncode, 0)
            self.assertEqual(saved, (folder / "edition.json").read_bytes())

    def test_measured_interventions(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "interventions"
            run = self.cli(folder, "--width", "277", "--height", "193", "--steps", "4",
                           "--region", "shell=1.4", "--compare-regions")
            self.assertEqual(run.returncode, 0, run.stderr)
            manifest = json.loads((folder / "edition.json").read_text())
            with Image.open(folder / "regions.png") as im:
                mask = np.asarray(im).copy()
            with (folder / "region-densities.csv").open() as stream:
                measurements = list(csv.DictReader(stream))
            self.assertEqual(len(measurements), 18)
            cells = ("sky", "shoal", "shell")
            for row in measurements:
                with Image.open(folder / row["file"]) as im:
                    values = np.asarray(im)[mask == cells.index(row["region"])]
                self.assertEqual(values.size, int(row["pixels"]))
                self.assertAlmostEqual(values.mean(), float(row["mean_gray"]), places=6)
                self.assertAlmostEqual(-math.log10(values.mean()/255), float(row["density"]), places=6)
            shell, shoal = manifest["variants"]
            self.assertAlmostEqual(shell["region_gains"]["shell"], .28)
            self.assertEqual(shoal["region_gains"]["shell"], 1.4)
            self.assertEqual(shoal["region_gains"]["shoal"], .2)
            ref = manifest["states"][-1]["regions"]
            for variant, target, other in ((shell, "shell", "shoal"), (shoal, "shoal", "shell")):
                effect = variant["regions"][target]["density"] - ref[target]["density"]
                adjacent = variant["regions"][other]["density"] - ref[other]["density"]
                self.assertGreater(effect, .10)
                self.assertLess(adjacent, .04)
            middle = manifest["states"][1:-1]
            self.assertEqual(len({row["label"] for row in middle}), len(middle))

    def test_invalid_arguments_have_no_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "invalid"
            for args in (("--exposure", "nan"), ("--seed", "-2"), ("--region", "sea=1"),
                         ("--region", "shell=inf"), ("--steps", "1"), ("--width", "16")):
                with self.subTest(args=args):
                    self.assertNotEqual(self.cli(folder, *args).returncode, 0)
                    self.assertFalse(folder.exists())


if __name__ == "__main__":
    unittest.main()
