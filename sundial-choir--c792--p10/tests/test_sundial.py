import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

import numpy as np

import sundial as s


class TestScore(unittest.TestCase):
    def test_prime_changes_and_closure(self):
        for seed in (-2**70, 0, 1, 1843):
            for name, p in [("dawn",5), ("noon",7), ("vesper",3)]:
                cycle, rows = s.make_rows(name, seed)
                self.assertEqual(sorted(cycle), list(range(p)))
                self.assertEqual(len({tuple(row) for row in rows}), p)
                for idx, row in enumerate(rows):
                    self.assertEqual(sorted(row), list(range(p)))
                    for a, b in zip(row, rows[(idx+1)%p]):
                        self.assertEqual(b, cycle[(cycle.index(a)+1)%p])

    def test_seed_and_standalone_selection(self):
        self.assertNotEqual(s.make_rows("noon", -42), s.make_rows("noon", 1843))
        for rate in (16000, 44100):
            suite, all_notes = s.score(-42, "suite", rate)
            for section in suite:
                name = section['name']
                single, notes = s.score(-42, name, rate)
                offset = section["start_frame"] - single[0]["start_frame"]
                full = [e for e in all_notes if e["movement"] == name]
                self.assertEqual([e["id"] for e in full], [e["id"] for e in notes])
                for a,b in zip(full, notes):
                    self.assertLessEqual(abs(a["start_frame"]-b["start_frame"]-offset), 1)
                    self.assertEqual(a["midi"], b["midi"])

    def test_readable_score_against_exported_strikes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            s.write_edition(path, 8, "suite", 16000)
            with (path/"strikes.csv").open() as f:
                ledger = list(csv.DictReader(f))
            text = (path/"score.md").read_text()
        pitches = {50:"D3",55:"G3",57:"A3",62:"D4",64:"E4",65:"F4",
                   67:"G4",69:"A4",71:"B4",72:"C5"}
        for name, section in zip(("dawn","noon","vesper"), text.split("\n## ")[1:]):
            leaders = [e for e in ledger if e["movement"]==name and e["voice"]=="1" and e["row"]!="0"]
            for e in leaders:
                midi = int(e["midi"])
                self.assertIn(f"| {e['bell']} | {pitches[midi]} | {midi} |", section)
            for e in ledger:
                if e["row"] == "0" and e["movement"] == name:
                    m, f = int(e["midi"]), int(e["start_frame"])
                    self.assertIn(f"| {e['voice']} | {f} | {f/16000:.5f} | {pitches[m]} | {m} |", section)
        self.assertEqual(text.count("### Coda"), 1)

    def test_canon_and_coda(self):
        _, events = s.score(1843, "suite", 24000)
        idx = {e["id"]:e for e in events}
        self.assertEqual(len(idx), 5*5*2 + 7*7*3 + 3*3*2 + 2)
        known = {"dawn": [(0,0), (16200,12)], "noon": [(0,0),(8100,12),(24300,-12)],
                 "vesper":[(0,0),(27720,12)]}
        for e in events:
            if e["row"]:
                leader = idx[e["source"]]
                self.assertEqual((e["start_frame"]-leader["start_frame"], e["midi"]-leader["midi"]),
                                 known[e["movement"]][e["voice"]-1])
        self.assertEqual([e["midi"] for e in events if e["row"] == 0], [50,62])
        self.assertEqual([idx[f"dawn.1.{i}.1"]["start_frame"] for i in range(1,6)],
                         [2400,15360,21840,28320,41280])


class TestAudio(unittest.TestCase):
    def test_isolated_mode_frequencies_and_decay(self):
        # MIDI 69 is 440 Hz. Independent expected bronze hum, prime, tierce and rim.
        rate = 24000
        note = s.ring("bronze",0,69,rate)
        segment = note[:rate]
        bins = np.abs(np.fft.rfft(segment * np.hanning(rate)))
        for f in [220.44,440,526.68,658.68,881.32,1314.72,1832.16,2432.32]:
            i = round(f)
            self.assertAlmostEqual(i-2 + np.argmax(bins[i-2:i+3]), f, delta=.65)
            self.assertGreater(bins[i], 4*np.mean(bins[i+6:i+11]))
        self.assertLess(np.std(note[rate:2*rate]), .14*np.std(segment))
        self.assertEqual((note[0],note[-1]),(0,0))

    def test_stems_align_sum_and_preserve_master(self):
        def read_pcm(path):
            with wave.open(str(path)) as w:
                self.assertEqual(w.getparams()[:3], (2,2,16000))
                return np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").reshape(-1,2).astype("int32")

        with tempfile.TemporaryDirectory() as tmp:
            for movement, expected in [("noon", 3), ("vesper", 2)]:
                base = Path(tmp)/movement
                subprocess.run([sys.executable, s.__file__, "--seed", "-215", "--stems",
                                "--out", str(base), "--movement", movement, "--rate", "16000"],
                               check=True, capture_output=True)
                meta = json.loads((base/"edition.json").read_text())
                with (base/"strikes.csv").open() as f:
                    ledger = list(csv.DictReader(f))
                master = read_pcm(base/"sundial.wav")
                self.assertEqual(len(meta["stem_files"]), expected)
                total = np.zeros_like(master)
                for voice, filename in meta["stem_files"].items():
                    stem = read_pcm(base/filename)
                    self.assertEqual(stem.shape, master.shape)
                    onset = min(int(e["start_frame"]) for e in ledger if e["voice"]==voice)
                    self.assertEqual(np.flatnonzero(stem.any(axis=1))[0], onset+1)
                    self.assertLess(np.max(np.abs(stem)), 32767)
                    total += stem
                self.assertLessEqual(np.max(np.abs(master-total)), 1)
                dry = Path(tmp)/(movement+"-master")
                dry.mkdir()
                normal = s.write_edition(dry, -215, movement, 16000)
                self.assertEqual(normal["wav_sha256"], meta["wav_sha256"])
                self.assertFalse((dry/"stems").exists())

    def test_cli_outputs_and_collision(self):
        script = str(Path(s.__file__).resolve())
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"piece"
            cmd = [sys.executable, script, "--out", str(dest), "--seed", "-3",
                   "--rate", "16000", "--movement", "vesper"]
            subprocess.run(cmd, check=True, capture_output=True)
            with (dest/"strikes.csv").open() as f:
                strikes = list(csv.DictReader(f))
            meta = json.loads((dest/"edition.json").read_text())
            with wave.open(str(dest/"sundial.wav")) as w:
                self.assertEqual(w.getparams()[:4], (2,2,16000,meta["frames"]))
                audio = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1,2)
            self.assertEqual(len(strikes), 20)
            self.assertTrue(np.all(audio[:int(strikes[0]["start_frame"])] == 0))
            self.assertEqual(abs(audio).max(), 28343)
            self.assertGreater(np.std(audio[:,0]-audio[:,1]), 50)
            self.assertEqual(np.max(abs(audio[-300:])), 0)
            digest = hashlib.sha256((dest/"sundial.wav").read_bytes()).hexdigest()
            self.assertEqual(digest, meta["wav_sha256"])
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode,0)
            self.assertEqual(digest, hashlib.sha256((dest/"sundial.wav").read_bytes()).hexdigest())
            cmd[3] = str(Path(tmp)/"repeat")
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(digest, json.loads((Path(cmd[3])/"edition.json").read_text())["wav_sha256"])


if __name__ == "__main__":
    unittest.main()
