import csv
import io
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest

ROOT = Path(__file__).parent.resolve()


class Performance(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "foundry.py"), *map(str, args)],
                              capture_output=True, text=True)

    def test_score_to_wire(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            r = self.run_cli("build", ROOT/"examples/lantern.scl", ROOT/"examples/lantern.kbm", out)
            self.assertEqual(r.returncode, 0, r.stderr)
            rows = list(csv.DictReader((out/"keys.csv").read_text().splitlines()))
            self.assertEqual(len(rows), 128)
            self.assertAlmostEqual(float(rows[63]["target_hz"]), 330)
            self.assertAlmostEqual(float(rows[56]["target_hz"]), 110)
            self.assertAlmostEqual(float(rows[70]["target_hz"]), 990)
            self.assertEqual(rows[61]["status"], "hole")
            self.assertEqual(rows[46]["status"], "outside")
            for row in rows:
                if row["status"] == "tuned":
                    self.assertLessEqual(abs(float(row["error_cents"])), 50/16384+1e-8)
            decoded = self.run_cli("decode", out/"tuning.syx")
            self.assertEqual(decoded.returncode, 0, decoded.stderr)
            wire = list(csv.DictReader(io.StringIO(decoded.stdout)))
            self.assertEqual(len(wire), sum(row["status"]=="tuned" for row in rows))
            self.assertTrue(all(int(row["key"])!=61 for row in wire))

    def test_wire_known_vector(self):
        with TemporaryDirectory() as tmp:
            syx = Path(tmp)/"hand.syx"
            syx.write_bytes(bytes.fromhex("F0 7F 7F 08 02 03 02 3C 45 40 00 3E 7F 7F 7F F7"))
            r = self.run_cli("decode", syx)
            self.assertEqual(r.returncode, 0, r.stderr)
            rows = list(csv.DictReader(io.StringIO(r.stdout)))
            self.assertEqual(float(rows[0]["decoded_midi"]), 69.5)
            self.assertEqual(rows[1]["status"], "no_change")
            syx.write_bytes(syx.read_bytes()[:-2]+bytes([247]))
            self.assertNotEqual(self.run_cli("decode", syx).returncode, 0)

class Boundaries(unittest.TestCase):
    def test_encode_carry_reserved_and_upper_limit(self):
        from foundry import encode
        self.assertEqual(encode(69 + (16383.75/16384)), bytes((70,0,0)))
        self.assertEqual(encode(128-2/16384), bytes((127,127,126)))
        for pitch in (-0.1, 128-1/16384, float("nan")):
            with self.assertRaises(ValueError):
                encode(pitch)

    def test_scale_blank_description_and_annotations(self):
        from scala_map import read_scale
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"blank.scl"
            p.write_bytes(b"! test\n\n 3\n-3.0 label\n5/4 E\n3 period\n")
            s = read_scale(p)
            self.assertEqual(s.name, "")
            self.assertEqual(s.cents(1), -3)
            self.assertAlmostEqual(s.cents(-1), 1200*math.log2(5/12))

    def test_stride_unequal_scale_and_negative_cycle(self):
        from scala_map import Keyboard, Scale
        s = Scale("unequal",(100,300,770))
        k = Keyboard(0,127,60,60,220,2,(0,1,None,2))
        self.assertEqual(k.location(65,s)[3], 770)
        self.assertEqual(k.location(57,s)[3], -470)
        self.assertIsNone(k.location(58,s)[3])

    def test_divide_full_keyboard_into_127_and_one(self):
        from foundry import compile_map
        from scala_map import Keyboard, Scale
        from mts_read import read_stream
        s = Scale("12edo",tuple(range(100,1201,100)))
        kb = Keyboard(0,127,60,69,440,0,())
        blob, rows = compile_map(s,kb,3,11,127)
        decoded = list(read_stream(blob))
        self.assertEqual([decoded[126]["frame"],decoded[127]["frame"]], [1,2])
        self.assertEqual(decoded[127]["program"], 11)
        self.assertAlmostEqual(max(abs(r["error_cents"]) for r in rows), 0)
        self.assertEqual(decoded[0]["word"], "00 00 00")

    def test_reference_outside_range_and_hole(self):
        from foundry import compile_map
        from scala_map import Keyboard, Scale
        from dataclasses import replace
        k = Keyboard(60,64,60,62,220,1,(0,None))
        s = Scale("2:1",(1200,))
        _, rows = compile_map(s,replace(k,reference=58),127,0,2)
        self.assertAlmostEqual(rows[60]["target_hz"], 440)
        with self.assertRaisesRegex(ValueError, "unmapped"):
            compile_map(s,replace(k,reference=61),127,0,2)

class AuditionBoundaries(unittest.TestCase):
    def audition(self, directory, body):
        folder = Path(directory)
        syx, score, wav = [folder/name for name in ("tuning.syx","notes.csv","output.wav")]
        syx.write_bytes(bytes.fromhex("F0 7F 7F 08 02 00 01 7F 7F 00 00 F7"))
        score.write_text("beat,key,beats,gain\n"+body)
        cmd = [sys.executable, "-B", str(ROOT/"foundry.py"), "play-score", str(syx),str(score),str(wav)]
        return subprocess.run(cmd, capture_output=True, text=True), wav

    def test_high_key_renders_at_its_fundamental(self):
        from array import array
        import wave
        with TemporaryDirectory() as tmp:
            r, wav = self.audition(tmp,"0,127,1,1\n")
            self.assertEqual(r.returncode, 0, r.stderr)
            with wave.open(str(wav)) as stream:
                rate = stream.getframerate()
                sig = array("h", stream.readframes(rate//2))
            self.assertGreater(max(sig), 1000)
            crossings = sum(a <= 0 < b for a,b in zip(sig,sig[1:]))
            self.assertAlmostEqual(crossings * 2, 12543.854, delta=4)

    def test_missing_extra_and_invalid_columns_report_row(self):
        for body in ("0,127,1\n", "0,127,1,1,2\n", "0,127,no,1\n", "0,,1,1\n"):
            with self.subTest(body=body), TemporaryDirectory() as tmp:
                r,wav = self.audition(tmp,body)
                self.assertEqual(r.returncode,2,r.stderr)
                self.assertIn("score line 2:",r.stderr)
                self.assertNotIn("Traceback",r.stderr)
                self.assertFalse(wav.exists())

class Interchange(unittest.TestCase):
    def test_declared_map_pads_trailing_holes(self):
        from scala_map import read_keyboard, Scale
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"partial.kbm"
            p.write_text("4\n0\n127\n60\n60\n220\n2\n0\n1\n")
            k = read_keyboard(p)
            self.assertEqual(k.slots,(0,1,None,None))
            self.assertIsNone(k.location(63,Scale("s",(100,300,770)))[2])
            p.write_text("0\n0\n127\n60\n60\n220\n42\n")
            linear = read_keyboard(p)
            linear.validate()
            self.assertEqual(linear.location(59,Scale("s",(100,300,770)))[2:],(-1,-470))
