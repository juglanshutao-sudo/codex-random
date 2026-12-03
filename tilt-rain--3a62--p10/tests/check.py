"""Exercise the released score, physics edges, ledger parser, and public CLI."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tube


def example(angle=45):
    return dict(duration=1, seed=20, grains=2, gesture=[[0, angle], [1, angle]])


class Suite(unittest.TestCase):
    def test_empty_horizontal_and_endstop(self):
        self.assertEqual(tube.simulate(example(0), .4), [])
        self.assertEqual(tube.simulate(example(), 1), [])
        self.assertTrue(tube.simulate(example(), 0))

    def test_contact_reversal(self):
        s = example()
        s.update(duration=2, grains=1, seed=7,
                 gesture=[[0, 70], [.62, 70], [.63, -70], [2, -70]])
        self.assertEqual([h[2] for h in tube.simulate(s, 0)], [1,2,3,3,2,1,0])

    def test_wrong_types_and_nonfinite(self):
        for key, value in [("grains", True), ("duration", float("nan")),
                           ("gesture", [[0, 0], [0, 50]]), ("seed", -1)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                tube.check_score(dict(example(), **{key: value}))

    def test_released_pcm_and_reperformance(self):
        s = json.loads((ROOT/"score.json").read_text())
        meta, events = tube.read_ledger(ROOT/"demo/contacts.tsv")
        self.assertEqual(tube.simulate(s), events)
        pcm = tube.stereo(meta, events)
        decoded = subprocess.check_output(["ffmpeg", "-v", "error", "-i",
                          str(ROOT/"demo/suite.flac"), "-f", "s16le", "-"])
        self.assertEqual(pcm.tobytes(), decoded)
        self.assertLess(np.corrcoef(pcm.T)[0, 1], .9)
        self.assertLess(np.max(abs(pcm)), 29205)
        self.assertTrue(np.any(pcm[-8*tube.RATE:]))
        self.assertFalse(np.any(pcm[-2*tube.RATE:]))

    def test_invalid_ledger_reports_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"ledger.tsv"
            tube.write_ledger(path, example(), [(3,1,42,1,10)])
            with self.assertRaisesRegex(ValueError, "row 3"):
                tube.read_ledger(path)

    def test_flat_score_normal_entry_and_existing_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path/"flat.json").write_text(json.dumps(example(0)))
            args = ["perform", path/"flat.json", path/"flat", "--format", "wav"]
            args = list(map(str, args))
            with contextlib.redirect_stdout(io.StringIO()):
                tube.main(args)
                tube.main(["replay", str(path/"flat/contacts.tsv"), str(path/"again.wav")])
            self.assertEqual((path/"flat/suite.wav").read_bytes(), (path/"again.wav").read_bytes())
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as ex:
                tube.main(args)
            self.assertEqual(ex.exception.code, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
