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
sys.path.insert(0, str(ROOT/"evidence"))
from memory import make
from stem_check import compare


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

    def test_edited_and_silent_score_sheets(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            s = json.loads((ROOT/"tests/fixtures/two-scenes.json").read_text())
            def perform(name, score):
                src = tmp/(name + ".json")
                src.write_text(json.dumps(score))
                target = tmp/name
                with contextlib.redirect_stdout(io.StringIO()):
                    tube.main(["perform",str(src),str(target),"--format","wav"])
                self.assertEqual(json.loads((target/"score.json").read_text()), score)
                return (target/"listening-score.png").read_bytes()
            first = perform("first", s)
            retitled = perform("retitled", dict(s, title="雨 Rain"))
            changed_row = dict(s, movements=[s["movements"][0], {"at": 1.44, "title":"Hold"}])
            self.assertNotEqual(first, retitled)
            self.assertNotEqual(first, perform("changed_row", changed_row))
            silent = perform("flat", dict(s, gesture=[[0,0],[2,0]]))
            self.assertNotEqual(silent, first)
            self.assertEqual(tube.read_ledger(tmp/"flat/contacts.tsv")[1], [])
            self.assertNotEqual(first, (ROOT/"demo/listening-score.png").read_bytes())

    def test_stems_carry_contact_classes_and_sum_to_master(self):
        self.assertEqual(compare(ROOT/"demo")["mismatching_samples"], 0)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for station, silent in [(0, "baffles"), (1, "caps")]:
                take=root/str(station)
                take.mkdir()
                tube.write_ledger(take/"data.tsv",example(),[(0,0,station,1,18000)])
                meta, hits=tube.read_ledger(take/"data.tsv")
                mixed=tube.write_stems(take/"stems",meta,hits,"wav")
                tube.write_audio(take/"suite.wav",mixed)
                null=compare(take)
                self.assertEqual(null["mismatching_samples"],0)
                self.assertIsNone(null["stem_peaks_dbfs"][silent])
                self.assertTrue(np.any(mixed))

    def test_memory_pair(self):
        rows, events = make()
        meta, stored = tube.read_ledger(ROOT/"demo/memory/contacts.tsv")
        self.assertEqual(events, stored)
        for original, reset in [(rows[0], rows[1]), (rows[2], rows[3])]:
            self.assertEqual([e for e in original["events"] if e[0] < .825],
                             [e for e in reset["events"] if e[0] < .825])
        self.assertEqual(rows[1]["first_station"], rows[3]["first_station"])
        self.assertNotEqual(rows[0]["first_station"], rows[2]["first_station"])
        self.assertTrue(all(r["first_direction"]==-1 for r in rows))
        decoded=subprocess.check_output(["ffmpeg","-v","error","-i",
                            str(ROOT/"demo/memory/memory.flac"),"-f","s16le","-"])
        self.assertEqual(tube.stereo(meta,events).tobytes(),decoded)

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
