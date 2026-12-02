import csv
import hashlib
import json
import tempfile
import unittest
import wave
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

from engine import simulate, synthesize
from organ import clip, render
from score import RATE, load, midi

BASE = "title Probe\ntempo 60\nlength 3\ninitial 0.5\nstops 0 foundation\n"


class Instrument(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.path = Path(self.scratch.name) / "input.breath"

    def score(self, body, base=BASE):
        self.path.write_text(base+body, encoding="utf-8")
        return load(self.path)

    def test_parse_and_boundaries(self):
        self.assertEqual(midi("C#4"), midi("Db4"))
        for body in ("keys 0 1 A4 A4", "keys 2 2 A4", "keys 0 nan A4", "stops 1 imaginary",
                     "stops 0 off", "keys 0 1.1 A4\nkeys 1 1 A4", "pump 0 1 .1\npump .9 1 .1",
                     "cue 1 x\ncue 2 x", "cue 1 ../../x"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.score(body)
        self.assertEqual(len(self.score("keys 0 1 A4\nkeys 1 1 A4").notes),2)

    def test_dry_then_recover_while_keys_held(self):
        s = self.score("keys 0 3 A4\npump 1 .5 .8", BASE.replace("initial 0.5","initial 0"))
        grid, press, ledger, dry = simulate(s)
        pcm = synthesize(s,grid,press)
        self.assertTrue(np.all(pcm[:RATE] == 0))
        self.assertTrue(np.any(pcm[2*RATE:]))
        self.assertEqual(dry[0][0],0)
        self.assertLess(dry[0][1], 1.1*RATE)

    def test_shared_draw_and_rank_changes(self):
        mono = simulate(self.score("keys 0 3 A4"))[2][-1][-2]
        chord = simulate(self.score("keys 0 3 A4 C4 E4"))[2][-1][-2]
        self.assertGreater(mono, chord)
        s = self.score("keys 0 3 A4\nstops 1 off\nstops 2 octave")
        grid,p,ledger,_ = simulate(s)
        pcm = synthesize(s,grid,p)
        self.assertTrue(np.all(pcm[RATE:2*RATE] == 0))
        for start,target in ((.2,440),(2.2,880)):
            w = pcm[int(start*RATE):int((start+.25)*RATE)]
            dominant = np.argmax(abs(np.fft.rfft(w*np.hanning(len(w))))) * RATE/len(w)
            self.assertAlmostEqual(dominant,target, delta=4)

    def test_feeder_bypass_and_rest(self):
        body = "keys 0 3 A4\npump 0 .8 .8\npump 2 .8 .8"
        base = BASE.replace("initial 0.5", "initial 0")
        for mode in ("direct", "reservoir"):
            s = self.score(body, base + f"wind {mode}\n")
            grid,p,rows,dry = simulate(s)
            pcm = synthesize(s,grid,p)
            self.assertTrue(np.any(pcm[RATE//4:RATE//2]))
            if mode == "direct":
                self.assertTrue(np.all(pcm[RATE:2*RATE] == 0))
                self.assertTrue(all(r[9] == r[10] == 0 for r in rows))
                self.assertIn([int(.8*RATE),2*RATE],dry)
            else:
                self.assertTrue(np.any(pcm[RATE:2*RATE]))
            for row in rows:
                self.assertAlmostEqual(row[9]+row[5],row[10]+row[7]+row[8])
        s = self.score("keys 0 3 A4\npump 1 .002 .6", base + "wind direct\n")
        grid, pressure, _, _ = simulate(s)
        self.assertTrue(np.any(synthesize(s, grid, pressure)[RATE:RATE+48]))
        with self.assertRaisesRegex(ValueError, "set initial"):
            self.score(body, BASE + "wind direct\n")
        with self.assertRaisesRegex(ValueError, "wind must"):
            self.score(body, base + "wind invented\n")

    def test_clip_refuses_replaced_pcm_outside_cue(self):
        self.score("keys 0 2 A4\ncue 0 first\ncue 1 last")
        bundle = self.path.parent / "bundle"
        render(self.path, bundle)
        audio = bundle / "performance.wav"
        with wave.open(str(audio)) as source:
            params = source.getparams()
            samples = bytearray(source.readframes(source.getnframes()))
        samples[42] ^= 1
        with wave.open(str(audio), "wb") as dest:
            dest.setparams(params)
            dest.writeframes(samples)
        target = bundle / "last.wav"
        with self.assertRaisesRegex(ValueError, "PCM checksum"):
            clip(bundle, "last", target)
        self.assertFalse(target.exists())

    def test_export_conservation_and_bit_exact_clip(self):
        self.score("keys 0 2.3 F#4 A4\npump 0 1 1\ncue 0 one\ncue 1 two")
        out = self.path.parent / "bundle"
        render(self.path,out)
        with self.assertRaises(ValueError):
            render(self.path,out)
        meta = json.loads((out/"performance.json").read_text())
        self.assertGreater(meta["total_spilled"],0)
        self.assertAlmostEqual(.5+meta["total_pumped"], meta["final_reserve"]+meta["total_spent"]+meta["total_spilled"], places=7)
        self.assertEqual(ET.parse(out/"registration.svg").getroot().tag.split("}")[-1], "svg")
        with (out/"air.csv").open() as f:
            rows = list(csv.DictReader(f))
        for i,row in enumerate(rows):
            self.assertAlmostEqual(float(row["reserve_in"])+float(row["pumped"]),float(row["reserve_out"])+float(row["spent"])+float(row["spilled"]), places=7)
            self.assertEqual(int(row["start_frame"]),int(rows[i-1]["end_frame"]) if i else 0)
        target = out/"cue.wav"
        clip(out,"two",target)
        with wave.open(str(out/"performance.wav")) as w:
            pcm=w.readframes(w.getnframes())
        self.assertEqual(hashlib.sha256(pcm).hexdigest(),meta["pcm_sha256"])
        with wave.open(str(target)) as w:
            self.assertEqual(w.readframes(w.getnframes()),pcm[2*RATE:])
        with self.assertRaises(ValueError):
            clip(out,"missing",target)


if __name__=="__main__":
    unittest.main()
