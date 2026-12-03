import json
from pathlib import Path
import tempfile
import unittest
import wave

import numpy as np
from audition import export_pair
from render import load_scores, SCORES
from scatter import RATE


class AuditionTests(unittest.TestCase):
    def setUp(self):
        self.scene = load_scores(SCORES)[1]
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "edition"
        self.addCleanup(self.tmp.cleanup)

    def read_pair(self):
        with wave.open(str(self.out / "pair.wav")) as src:
            self.assertEqual((src.getframerate(), src.getnchannels(), src.getsampwidth()), (RATE, 2, 2))
            return np.frombuffer(src.readframes(src.getnframes()), dtype="<i2").reshape(4, -1, 2)

    def test_repeat_position_preserves_identical_strike(self):
        export_pair(self.scene, 1, self.scene["hits"][0][0], self.out)
        a, b, echoes_a, echoes_b = self.read_pair()
        np.testing.assert_array_equal(a, b)
        np.testing.assert_array_equal(echoes_a, echoes_b)
        self.assertFalse(np.array_equal(a, echoes_a))
        with self.assertRaisesRegex(ValueError, "new output"):
            export_pair(self.scene, 1, 0, self.out)

    def test_walking_moves_returns_without_changing_clock(self):
        report = export_pair(self.scene, 1, 16, self.out)
        a, b, echoes_a, echoes_b = self.read_pair()
        self.assertFalse(np.array_equal(a, b))
        self.assertFalse(np.array_equal(echoes_a, echoes_b))
        self.assertEqual(report, json.loads((self.out / "timing.json").read_text()))
        for part, timing in zip((echoes_a, echoes_b), report["arrivals_ms_by_ear"].values()):
            for ch, details in enumerate(timing):
                first = np.flatnonzero(part[:, ch])[0]
                self.assertLessEqual(abs(first - details["first_return_ms"] * RATE / 1000), 2)
        self.assertEqual([row["sample"] for row in report["segments"]], [0, RATE, 2*RATE, 3*RATE])

    def test_bad_inputs_leave_no_directory(self):
        for index, other in [(0, 0), (100000, 1), (1, float("nan")), (1, -1)]:
            with self.assertRaises(ValueError):
                export_pair(self.scene, index, other, self.out)
            self.assertFalse(self.out.exists())
