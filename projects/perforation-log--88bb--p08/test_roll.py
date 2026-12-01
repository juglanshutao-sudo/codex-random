"""Exercise the normal CLI and independently read its Standard MIDI File output."""
import csv
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from PIL import Image
from validate_archive import comparison

ROOT = Path(__file__).resolve().parent


def read_rows(path):
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def read_midi(path):
    blob = path.read_bytes()
    assert blob[:4] == b"MThd" and blob[14:18] == b"MTrk"
    length, fmt, tracks, division = struct.unpack(">IHHH", blob[4:14])
    assert (length, fmt, tracks) == (6, 0, 1)
    assert int.from_bytes(blob[18:22], "big") == len(blob)-22
    tick, i, events, tempo = 0, 22, [], None
    while i < len(blob):
        delta = 0
        for _ in range(4):
            byte = blob[i]
            i += 1
            delta = 128 * delta + (byte & 127)
            if byte < 128:
                break
        else:
            raise ValueError("bad MIDI delta time")
        tick += delta
        status = blob[i]
        i += 1
        if status == 0xff:
            kind, count = blob[i:i+2]
            i += 2
            if kind == 0x2f:
                assert count == 0 and i == len(blob)
                return events, tick, division, tempo
            assert kind == 0x51 and count == 3
            tempo = int.from_bytes(blob[i:i+count], "big")
            i += count
        else:
            assert status in (0x80, 0x90)
            pitch, velocity = blob[i:i+2]
            assert pitch < 128 and velocity < 128
            events.append((tick, status == 0x90 and velocity > 0, pitch))
            i += 2
    raise ValueError("missing End of Track")


class TestRoll(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.dest = self.work / "report"
        self.config = dict(axis="x", pixels_per_second=2, radius=0,
            tracks=[dict(label="A",position=1,pitch=64)], segments=[])

    def add(self, name, size=(12, 4), points=(), **spec):
        im = Image.new("L", size, 220)
        for p in points:
            im.putpixel(p, 10)
        im.save(self.work / f"{name}.png")
        segment = dict(id=name, image=f"{name}.png", offset=0, direction="forward", polarity="dark")
        segment.update(spec)
        self.config["segments"].append(segment)

    def cli(self, path=None, ok=True, name="report"):
        self.dest = self.work / name
        if path is None:
            path = self.work / "scan.json"
            path.write_text(json.dumps(self.config))
        proc = subprocess.run([sys.executable, "-B", str(ROOT/"roll.py"), str(path), str(self.dest)],
                              text=True, capture_output=True)
        if ok:
            self.assertEqual(proc.returncode, 0, proc.stderr)
        else:
            self.assertNotEqual(proc.returncode, 0)
            self.assertNotIn("Traceback", proc.stderr)
        return proc

    def notes(self):
        return [(int(r["start_px"]), int(r["end_px"])) for r in read_rows(self.dest/"notes.csv")]

    def test_archive_oracle_and_midi(self):
        self.cli(ROOT / "samples/roll.json")
        rows = read_rows(self.dest/"notes.csv")
        self.assertEqual(len(rows), 14)
        self.assertLess(max(abs(e) for _, _, a, b in comparison(self.dest) for e in (a,b)), 2)
        expected = sorted((int(r[key]), flag, int(r["midi_pitch"])) for r in rows
                          for key, flag in (("start_px",True),("end_px",False)))
        events, tick, div, tempo = read_midi(self.dest/"roll.mid")
        self.assertEqual(events, expected)
        self.assertEqual(tick, 571)
        self.assertAlmostEqual(tempo / (div*1e6), 1/600)
        self.assertEqual(len(read_rows(self.dest/"evidence.csv")),16)
        self.assertEqual(read_rows(self.dest/"conflicts.csv"),[])

    def test_reverse_vertical_and_trailing_silence(self):
        self.config["axis"] = "y"
        self.add("one", (3, 8), [(1,y) for y in (4,5,6)], direction="reverse")
        self.cli()
        self.assertEqual(self.notes(), [(1,4)])
        row = read_rows(self.dest/"evidence.csv")[0]
        self.assertEqual((row["source_from"],row["source_to"]),("4","7"))
        self.assertEqual(read_midi(self.dest/"roll.mid")[:2], ([(1,True,64),(4,False,64)],8))

    def test_silent_excerpt(self):
        self.add("silent")
        self.cli()
        self.assertEqual(read_midi(self.dest/"roll.mid")[:2], ([],12))

    def test_policy_and_conflict_trace(self):
        self.add("first",points=[(4,1),(5,1)])
        self.add("second",offset=4,points=[(0,1)])
        p = self.cli(ok=False)
        self.assertIn("overlap disagrees",p.stderr)
        self.assertFalse(self.dest.exists())
        self.config["overlap"] = "prefer_first"
        self.cli()
        self.assertEqual(self.notes(),[(4,6)])
        self.assertEqual(read_rows(self.dest/"conflicts.csv"),[
            dict(track="A",from_px="5",to_px="6",foreground="first",background="second")])

    def test_seam_denoising_keeps_complete_note(self):
        self.config["minimum_length"] = 3
        self.add("first",(6,3),[(5,1)])
        self.add("second",(4,3),[(0,1),(1,1),(2,1)],offset=5)
        self.cli()
        self.assertEqual(self.notes(),[(5,8)])

    def test_bridge_policy_and_source_rows(self):
        self.add("strip",(20,3),[(x,1) for x in [2,3,4,7,8,12,13]])
        self.cli()
        self.assertEqual(self.notes(), [(2,5),(7,9),(12,14)])
        self.config["bridge_gap_px"] = 2
        self.cli(name="bridged")
        self.assertEqual(self.notes(), [(2,9),(12,14)])
        self.assertEqual(read_rows(self.dest/"bridges.csv"),
                         [dict(note="N0001",from_px="5",to_px="7",length_px="2")])
        spans = [(r["source_from"],r["source_to"]) for r in read_rows(self.dest/"evidence.csv")]
        self.assertEqual(spans,[("2","5"),("7","9"),("12","14")])

    def test_linear_drift_and_clipped_edges(self):
        self.add("shifted",(9,5),[(x, 1+round(x/4)) for x in range(9)],shift=[0,2])
        self.cli()
        self.assertEqual(self.notes(),[(0,9)])
        row = read_rows(self.dest/"notes.csv")[0]
        self.assertEqual((row["open_at_start"],row["open_at_end"]),("1","1"))

    def test_unknown_time_vs_silence(self):
        self.add("one")
        self.add("two", offset=13)
        self.assertIn("unscanned interval",self.cli(ok=False).stderr)
        self.assertFalse(self.dest.exists())

    def test_out_of_bounds_and_existing_output(self):
        self.config["radius"] = 2
        self.add("strip")
        self.assertIn("outside image",self.cli(ok=False).stderr)
        self.config["radius"] = 0
        self.cli()
        before = (self.dest/"roll.mid").read_bytes()
        self.assertIn("already exists",self.cli(ok=False).stderr)
        self.assertEqual((self.dest/"roll.mid").read_bytes(), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
