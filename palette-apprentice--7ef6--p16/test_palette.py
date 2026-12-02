"""Contract checks for fitting, mapping and the user-visible CLI."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

from engine import fit, lloyd, map_rgb, metrics, rgb_to_lab, uniform_grid


ROOT = Path(__file__).resolve().parent
RED = (255, 0, 0)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)


class CoreTests(unittest.TestCase):
    def test_analytic_weighting_and_locks(self):
        ref = np.array([[RED] + [(20,) * 3] * 3 + [(80,) * 3]], dtype=np.uint8)
        model = fit(ref, 2, [RED], 2)
        self.assertEqual(model["swatches"], [
            {"rgb": list(RED), "locked": True}, {"rgb": [35] * 3, "locked": False}
        ])
        self.assertEqual(model["training"]["sse"], 8100)

    def test_two_color_and_sparse_budget(self):
        ref = np.array([[BLACK, RED, BLACK]], dtype=np.uint8)
        for budget in [2, 9]:
            model = fit(ref, budget, [], 42)
            self.assertEqual(model["budget"], budget)
            self.assertEqual(len(model["swatches"]), 2)
            self.assertEqual(model["training"]["sse"], 0)

    def test_lock_only_and_differs_from_ref(self):
        ref = np.array([[WHITE]], dtype=np.uint8)
        model = fit(ref, 1, [BLACK], 1)
        self.assertEqual(model["training"]["sse"], 195075)
        self.assertEqual(model["swatches"], [{"rgb": list(BLACK), "locked": True}])

    def test_repeatable_and_emitted_sse(self):
        ref = np.random.default_rng(7).integers(0, 256, (32, 24, 3), dtype=np.uint8)
        model = fit(ref, 8, [RED], 42)
        self.assertEqual(model, fit(ref, 8, [RED], 42))
        centers = [entry["rgb"] for entry in model["swatches"]]
        mapped, _ = map_rgb(ref, centers)
        oracle = sum(
            min(sum((int(x) - c) ** 2 for x, c in zip(pixel, center)) for center in centers)
            for row in ref for pixel in row
        )
        self.assertEqual(model["training"]["sse"], oracle)
        self.assertEqual(metrics(ref, mapped)["rgb_sse"], oracle)

    def test_empty_free_cluster_reseeds_without_moving_lock(self):
        colors = np.array([[0, 0, 0], [40, 40, 40], [100, 100, 100]], dtype=np.int32)
        counts = np.array([80, 10, 1])
        starting = np.array([BLACK, BLACK], dtype=np.int32)
        centers, _, converged = lloyd(colors, counts, starting, 1)
        self.assertTrue(converged)
        self.assertEqual(centers.tolist(), [list(BLACK), [45, 45, 45]])

    def test_mapping_ties_and_lab_known_values(self):
        ref = np.array([[[1] * 3, list(WHITE)]], dtype=np.uint8)
        mapped, indices = map_rgb(ref, [(0,) * 3, (2,) * 3])
        self.assertEqual(indices.tolist(), [[0, 1]])
        self.assertEqual(tuple(mapped[0, 0]), BLACK)
        lab = rgb_to_lab(np.array([BLACK, WHITE, RED], dtype=np.uint8))
        np.testing.assert_allclose(lab[0], [0, 0, 0], atol=0.001)
        np.testing.assert_allclose(lab[1], [100, 0, 0], atol=0.001)
        np.testing.assert_allclose(lab[2], [53.241, 80.092, 67.203], atol=0.005)

    def test_perceptual_assignment_and_fit_objective(self):
        cyan = (25, 64, 96)
        navy = (0, 0, 128)
        ref = np.array([[cyan, navy, cyan, RED, BLACK, cyan]], dtype=np.uint8)
        a_pixel = ref[:, :1]
        self.assertEqual(map_rgb(a_pixel, [BLACK, navy], distance="rgb")[1].item(), 1)
        self.assertEqual(map_rgb(a_pixel, [BLACK, navy], distance="lab")[1].item(), 0)
        fitted = fit(ref, 2, [BLACK], 49, distance="lab")
        self.assertEqual(fitted, fit(ref, 2, [BLACK], 49, distance="lab"))
        self.assertEqual(fitted["swatches"][0], {"rgb": list(BLACK), "locked": True})
        centers = [entry["rgb"] for entry in fitted["swatches"]]
        self.assertIn(tuple(centers[1]), set(map(tuple, ref.reshape(-1, 3))))
        feature_centers = np.rint(rgb_to_lab(centers) * 256).astype(np.int64)
        features = np.rint(rgb_to_lab(ref[0]) * 256).astype(np.int64)
        oracle = sum(
            min(sum((int(x) - int(y)) ** 2 for x, y in zip(rgb, center)) for center in feature_centers)
            for rgb in features
        )
        self.assertEqual(fitted["training"]["sse"], oracle)

    def test_fixed_baseline_respects_each_budget(self):
        for budget in [1, 2, 3, 8, 9, 16, 63, 128, 255, 256]:
            self.assertEqual(len(set(uniform_grid(budget))), budget)
        self.assertEqual(uniform_grid(2), [BLACK, WHITE])


class CliTests(unittest.TestCase):
    def run_cli(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, str(ROOT / "palette.py"), *map(str, args)],
            capture_output=True, text=True, check=False,
        )
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("error:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
        return result.stdout if ok else result.stderr

    def test_train_edit_refit_reopen_and_apply(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            reference, target = work / "ref.png", work / "target.png"
            Image.fromarray(np.array([[RED, RED, BLACK]], dtype=np.uint8)).save(reference)
            Image.fromarray(np.array([[BLACK, (4, 0, 0), WHITE]], dtype=np.uint8)).save(target)
            model, edited, refit = (work / name for name in ["fit.json", "edited.json", "refit.json"])
            first, again = work / "first.png", work / "again.png"
            self.run_cli("train", reference, "-k", 2, "--lock", "#FF0000", "-o", model)
            self.assertIn("#FF0000", self.run_cli("inspect", model))
            self.run_cli("edit", model, "--set", "1:#AA0000", "--lock-slot", 2, "-o", edited)
            self.assertIsNone(json.loads(edited.read_text())["training"])
            self.run_cli("refit", reference, edited, "--unlock-slot", 2, "-o", refit)
            reloaded = json.loads(refit.read_text())
            self.assertEqual(reloaded["swatches"][0], {"rgb": [170, 0, 0], "locked": True})
            self.run_cli("apply", refit, target, "-o", first)
            self.run_cli("apply", refit, target, "-o", again)
            self.assertEqual(first.read_bytes(), again.read_bytes())
            with Image.open(first) as indexed:
                self.assertEqual(indexed.mode, "P")
                self.assertEqual(indexed.size, (3, 1))
            comparison = work / "comparison"
            self.run_cli("compare", refit, target, "-o", comparison)
            report = json.loads((comparison / "report.json").read_text())
            with Image.open(comparison / "transfer.png") as rendered:
                values = list(rendered.convert("RGB").get_flattened_data())
            source = [BLACK, (4, 0, 0), WHITE]
            expected = sum(sum((a - b) ** 2 for a, b in zip(x, y)) for x, y in zip(source, values))
            self.assertEqual(report["results"]["transfer"]["rgb_sse"], expected)
            self.assertLessEqual(report["results"]["pillow_median_cut"]["codebook_size"], 2)

    def test_rejects_false_winner_and_impossible_fit_provenance(self):
        model = json.loads((ROOT / "examples/models/refitted.json").read_text())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.json"
            path.write_text(json.dumps(model))
            self.run_cli("inspect", path)

            false_winner = deepcopy(model)
            training = false_winner["training"]
            training["winning_attempt"] = 1
            training["attempts"][0]["sse"] += 1234
            training["sse"] = training["attempts"][0]["sse"]

            wrong_tie = deepcopy(model)
            training = wrong_tie["training"]
            first = training["attempts"][0]
            winner = training["attempts"][training["winning_attempt"] - 1]
            first["sse"] = winner["sse"]
            first["codebook_size"] = winner["codebook_size"]

            smaller_tie = deepcopy(model)
            training = smaller_tie["training"]
            winner = training["attempts"][training["winning_attempt"] - 1]
            first = training["attempts"][0]
            first["sse"] = winner["sse"]
            first["codebook_size"] = winner["codebook_size"]
            winner["codebook_size"] -= 1
            smaller_tie["swatches"].pop()

            truncated = deepcopy(model)
            training = truncated["training"]
            training["attempts"] = [training["attempts"][training["winning_attempt"] - 1]]
            training["winning_attempt"] = 1

            nonconverged = deepcopy(model)
            nonconverged["training"]["attempts"][0]["converged"] = False
            nonconverged["training"]["attempts"][0]["iterations"] = 1

            swapped_lock = deepcopy(model)
            swatches = swapped_lock["swatches"]
            swatches[1], swatches[2] = swatches[2], swatches[1]

            for name, corrupted, expected in [
                ("nonminimum winner", false_winner, "winner"),
                ("wrong tied winner", wrong_tie, "winner"),
                ("wrong smaller tied winner", smaller_tie, "winner"),
                ("missing restarts", truncated, "attempt sequence"),
                ("early nonconvergence", nonconverged, "fit attempt"),
                ("locks after free entries", swapped_lock, "locked swatches"),
            ]:
                with self.subTest(name=name):
                    path.write_text(json.dumps(corrupted))
                    error = self.run_cli("inspect", path, ok=False)
                    self.assertIn(expected, error)

    def test_lab_model_distance_survives_edit_refit_and_apply(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            ref, target = work / "ref.png", work / "target.png"
            Image.new("RGB", (2, 2), BLACK).save(ref)
            Image.new("RGB", (2, 2), (25, 64, 96)).save(target)
            model, edited, refitted = (work / name for name in ["model.json", "edited.json", "refitted.json"])
            self.run_cli("train", ref, "-k", 2, "--distance", "lab",
                         "--lock", "#000000", "--lock", "#000080", "-o", model)
            self.run_cli("edit", model, "--unlock-slot", 2, "-o", edited)
            self.run_cli("refit", ref, edited, "--lock-slot", 2, "-o", refitted)
            reread = json.loads(refitted.read_text())
            self.assertEqual(reread["distance"], "lab")
            self.assertEqual(reread["schema_version"], 2)
            output = work / "app.png"
            self.run_cli("apply", refitted, target, "-o", output)
            with Image.open(output) as image:
                self.assertEqual(image.convert("RGB").getpixel((0, 0)), BLACK)
            self.run_cli("compare", refitted, target, "-o", work / "comp")
            data = json.loads((work / "comp/report.json").read_text())
            self.assertIn("Lab", data["assignment"])
            self.assertEqual(output.read_bytes(), (work / "comp/transfer.png").read_bytes())

    def test_validation_errors_leave_inputs_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            image, target = work / "rgb.png", work / "rgba.png"
            Image.new("RGB", (2, 2), RED).save(image)
            Image.new("RGBA", (2, 2), (255, 0, 0, 0)).save(target)
            model = work / "model.json"
            before = image.read_bytes()
            self.run_cli("train", image, "-k", 0, "-o", model, ok=False)
            self.run_cli("train", image, "-k", 2, "--lock", "#FF0000", "--lock", "#FF0000", "-o", model, ok=False)
            self.run_cli("train", image, "-k", 2, "-o", image, ok=False)
            self.assertEqual(before, image.read_bytes())
            self.assertFalse(model.exists())
            self.run_cli("train", image, "-k", 1, "-o", model)
            self.run_cli("apply", model, target, "-o", work / "bad.png", ok=False)
            self.assertFalse((work / "bad.png").exists())
            corrupted = json.loads(model.read_text())
            corrupted["swatches"][0]["rgb"][0] = True
            model.write_text(json.dumps(corrupted))
            self.run_cli("inspect", model, ok=False)


if __name__ == "__main__":
    unittest.main()
