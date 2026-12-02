import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from separator import export, fit, load_model, read_wav, save_model, separate, write_pcm
from session import demo


class StemTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.work.name) / "session"
        cls.result = demo(cls.folder)
        cls.kit = cls.folder / "kit"
        cls.model = load_model(cls.kit / "kit.npz")

    @classmethod
    def tearDownClass(cls):
        cls.work.cleanup()

    def test_held_out_gains_and_failure(self):
        for result in self.result["kit"]["separation"].values():
            self.assertGreater(result["improvement_db"], 3.)
        for result in self.result["identical-timbre"]["separation"].values():
            self.assertLess(abs(result["improvement_db"]), .05)
        for case in self.result.values():
            self.assertLess(case["export"]["pcm_sum_peak_error"], .0001)

    def test_boundary_impulses_stereo_and_silence(self):
        rng = np.random.default_rng(60)
        for length in (1, 2, 128, 129, 511, 512, 24601):
            x = rng.uniform(-.4, .4, size=(length, 1))
            x = np.column_stack((x, -x))
            separated, _ = separate(self.model, x, steps=3)
            np.testing.assert_allclose(separated.sum(axis=0), x, atol=1e-11)
            np.testing.assert_allclose(separated[:, :, 0], -separated[:, :, 1], atol=1e-11)
        out, error = separate(self.model, np.zeros((10, 1)))
        self.assertEqual(np.abs(out).sum(), 0.)
        self.assertEqual(error, 0.)

    def test_dictionary_depends_on_solo_input(self):
        refit = fit(self.kit / "solo", rank=2)
        self.assertEqual(refit.basis.shape, (257, 6))
        self.assertTrue(np.all(refit.basis >= 0))
        hat, kick = (refit.basis[:, i:i + 2].sum(axis=1) for i in (0, 2))
        freq = np.fft.rfftfreq(512, 1 / refit.rate)
        self.assertGreater(np.average(freq, weights=hat), 5 * np.average(freq, weights=kick))

    def test_model_roundtrip_and_output_preservation(self):
        second = self.kit / "another.npz"
        save_model(second, self.model)
        np.testing.assert_array_equal(self.model.basis, load_model(second).basis)
        with self.assertRaises(FileExistsError):
            save_model(second, self.model)
        with self.assertRaisesRegex(ValueError, "already exists"):
            export(self.model, self.kit / "mix.wav", self.kit / "stems")

    def test_corrupt_and_unsupported_inputs(self):
        path = self.kit / "corrupt.npz"
        np.savez(path, metadata=json.dumps({"version": 999}))
        with self.assertRaisesRegex(ValueError, "unsupported model version"):
            load_model(path)
        write_pcm(self.kit / "wrong.wav", 44100, np.zeros(100))
        with self.assertRaisesRegex(ValueError, "expects 16000 Hz"):
            export(self.model, self.kit / "wrong.wav", self.kit / "unused")
        wavfile.write(self.kit / "nan.wav", 16000, np.array([np.nan], np.float32))
        with self.assertRaisesRegex(ValueError, "non-finite"):
            read_wav(self.kit / "nan.wav")

    def test_cli_train_and_split_without_training_directory(self):
        root = Path(self.work.name)
        tmp_model = root / "kit.npz"
        script = Path(__file__).with_name("stem.py")
        def run(*arguments):
            return subprocess.run([sys.executable, script, *arguments], check=True,
                                  capture_output=True, text=True)
        run("train", self.kit / "solo", tmp_model)
        before = self.kit / "solo"
        after = self.kit / "solo-hidden"
        before.rename(after)
        try:
            self.assertEqual(json.loads(run("inspect", tmp_model).stdout)["templates_per_label"], 3)
            result = run("split", tmp_model, self.kit / "mix.wav", root / "cli-stems")
            self.assertEqual(json.loads(result.stdout)["frames"], 64000)
            for label in self.model.labels:
                self.assertEqual((self.kit / "stems" / (label + ".wav")).read_bytes(),
                                 (root / "cli-stems" / (label + ".wav")).read_bytes())
        finally:
            after.rename(before)


if __name__ == "__main__":
    unittest.main()
