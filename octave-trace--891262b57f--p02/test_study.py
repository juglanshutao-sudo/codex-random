import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest
import wave

import numpy as np

from experiment import fit, predict, bootstrap, permute_pairs, SPECS, score_family
from pitch import analyze, synth, cents_and_events, RATE, WINDOW, HOP, FAMILIES
from score import rows, demo, read_model, BATCH_FRAMES

ROOT = Path(__file__).resolve().parent
DATA = ROOT/"evidence/main"


class PitchTests(unittest.TestCase):
    def test_trailing_frames_and_frequency(self):
        tone = np.sin(2*np.pi*200*np.arange(1900)/RATE)
        end, f, X, valid = analyze(tone)
        self.assertAlmostEqual(end[0], 0.064)
        self.assertTrue(valid.all())
        np.testing.assert_allclose(f, 200, atol=1)
        _, first, first_x, _ = analyze(tone[:WINDOW])
        np.testing.assert_allclose(first_x, X[:1], atol=1e-10)
        np.testing.assert_allclose(first, f[:1])

    def test_silence_and_invalid(self):
        self.assertFalse(analyze(np.ones(WINDOW))[3].any())
        for x in (np.zeros(WINDOW-1), np.zeros((WINDOW,2)), np.full(WINDOW, np.nan)):
            with self.assertRaises(ValueError):
                analyze(x)

    def test_event_definition(self):
        _, event = cents_and_events(np.array([110,220,440,660,880,440*2**(51/1200)]), 220)
        self.assertEqual(event.tolist(), [True,False,True,False,False,False])

    def test_data_reconstruction(self):
        a = synth("formant", 155, 10, -18, 4)
        np.testing.assert_array_equal(a, synth("formant", 155, 10, -18, 4))
        self.assertFalse(np.array_equal(a, synth("formant", 155, 10, -18, 5)))

    def test_control_preserves_joint_clip_structure(self):
        x = np.arange(8*9*8).reshape(8,9,8)
        p = permute_pairs(x, 125)
        np.testing.assert_array_equal(p[:,:,:6], x[:,:,:6])
        self.assertCountEqual([a.tobytes() for a in p[:,:,-2:]], [a.tobytes() for a in x[:,:,-2:]])
        self.assertFalse(np.array_equal(p,x))

    def test_constant_training_and_separation(self):
        x = np.zeros((30,8))
        for y in (np.zeros(30), np.ones(30), np.arange(30)%2):
            p = predict(fit(x, y, SPECS["odd"], 0.01), x)
            self.assertTrue(np.isfinite(p).all())
            np.testing.assert_allclose(p, y.mean(), atol=1e-7)

    def test_test_labels_cannot_change_selection(self):
        rng = np.random.default_rng(32)
        X = rng.normal(size=(21,9,8))
        y = (X[:,:,0] > 0).astype(float)
        train, dev, test = (np.arange(21)//7==i for i in range(3))
        p1, a, _ = score_family(X,y,train,dev,test,0)
        y[test] = 1-y[test]
        p2, b, _ = score_family(X,y,train,dev,test,0)
        self.assertEqual(a,b)
        for name in p1:
            np.testing.assert_array_equal(p1[name],p2[name])


class ArtifactTests(unittest.TestCase):
    def test_scores_and_interval_from_raw_rows(self):
        with gzip.open(DATA/"frames.csv.gz", "rt") as f:
            data = list(csv.DictReader(f))
        summary = json.loads((DATA/"summary.json").read_text())
        self.assertEqual(len(data), 1920*9)
        y = np.array([int(r["event"]) for r in data])
        errors = {n: (np.array([float(r["p_"+n]) for r in data]) - y)**2 for n in ("odd","selected")}
        self.assertEqual(y.sum(), summary["events"])
        for n,v in errors.items():
            self.assertAlmostEqual(v.mean(), summary["brier"][n], places=8)
        family = np.array([r["family"] for r in data])[::9]
        for name in FAMILIES:
            self.assertEqual((family==name).sum(),480)
        delta = (errors["selected"]-errors["odd"]).reshape(-1,9).mean(1)
        np.testing.assert_allclose(bootstrap(delta,family), summary["bootstrap_95"], atol=1e-9)

    def test_streaming_boundary_and_invalid_pcm(self):
        model = read_model(DATA/"model.json")
        size = WINDOW+BATCH_FRAMES*HOP
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"clip.wav"
            for rate, length in ((RATE, size),(8000,size),(RATE,WINDOW-1)):
                with wave.open(str(p), "wb") as fh:
                    fh.setparams((1,2,rate,0,"NONE","uncompressed"))
                    fh.writeframes(bytes(length*2))
                if rate==RATE and length==size:
                    result = list(rows(p,model))
                    self.assertEqual(len(result), BATCH_FRAMES+1)
                    self.assertEqual(result[-1], [f"{size/RATE:.3f}","","","silent"])
                else:
                    with self.assertRaises(ValueError):
                        list(rows(p,model))

    def test_demo_roundtrip_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"demo.wav"
            demo(p)
            with self.assertRaises(FileExistsError):
                demo(p)
            got = list(rows(p,read_model(DATA/"model.json")))
            with (ROOT/"evidence/example-scores.csv").open() as f:
                self.assertEqual(got,list(csv.reader(f))[1:])


if __name__ == "__main__":
    unittest.main()
