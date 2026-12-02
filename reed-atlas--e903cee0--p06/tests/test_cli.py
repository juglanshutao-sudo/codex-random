"""Read the emitted SMF independently of the compiler, through the public CLI."""
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
NS = {"s": "http://www.w3.org/2000/svg"}


def read_midi(path):
    data = path.read_bytes()
    assert data[:4] == b"MThd"
    assert struct.unpack(">IHH", data[4:12]) == (6, 0, 1)
    ppqn = int.from_bytes(data[12:14], "big")
    assert data[14:18] == b"MTrk"
    assert int.from_bytes(data[18:22], "big") == len(data) - 22
    seq = iter(data[22:])

    def var():
        n = 0
        for b in seq:
            n = n * 128 + b % 128
            if b < 128:
                return n
        raise AssertionError("truncated delta")

    time, notes, meta = 0, [], {}
    while True:
        time += var()
        op = next(seq)
        if op == 0xff:
            kind = next(seq)
            value = bytes(next(seq) for _ in range(var()))
            meta[kind] = value
            if kind == 0x2f:
                assert next(seq, None) is None
                return ppqn, notes, time, meta
        elif op == 0xc0:
            assert next(seq) == 78
        else:
            assert op in (0x90, 0x80)
            notes.append((time, op, next(seq)))
            next(seq)


class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.src = self.root / "tune.abc"
        self.out = self.root / "practice"

    def cli(self, verb, *options):
        return subprocess.run([sys.executable, str(PROJECT / "reed_atlas.py"),
                              verb, str(self.src), str(self.out), *options],
                              capture_output=True, text=True)

    def write(self, body, fields="M:4/4\nL:1/8\nQ:1/4=100\nK:D"):
        self.src.write_text("T:Trial & tune\n" + fields + "\n" + body + "\n")

    def compile(self):
        r = self.cli("compile")
        self.assertEqual(r.returncode, 0, r.stderr)
        return ET.parse(self.out / "sheet-01.svg").getroot()

    def test_timing_pitch_rest_and_svg(self):
        self.write("D>E F2 z2 d2 |]")
        img = self.compile()
        ppqn, notes, end, meta = read_midi(self.out / "performance.mid")
        self.assertEqual(ppqn, 480)
        self.assertEqual([(t,n) for t,k,n in notes if k==144],
                         [(0,74),(360,76),(480,78),(1440,86)])
        self.assertEqual([t for t,k,n in notes if k==128], [360,480,960,1920])
        self.assertEqual(end, 1920)
        self.assertEqual(meta[0x51], (600000).to_bytes(3,"big"))
        self.assertEqual(meta[0x58][:2], bytes((4,2)))
        nodes = img.findall(".//s:g[@data-duration]", NS)
        self.assertEqual([n.get("data-fingers") for n in nodes],
                         ["111111","111110","111100","rest","011111"])
        points = [float(n.get("data-x")) for n in nodes]
        self.assertAlmostEqual((points[1]-points[0])/(points[2]-points[1]), 3, places=3)
        self.assertIn("Trial & tune", "".join(img.itertext()))

    def test_accidental_propagates_and_resets(self):
        self.write("=c c c' c' | c4 |", "M:4/4\nL:1/4\nK:Dmaj")
        img = self.compile()
        nodes = img.findall(".//s:g[@data-duration]", NS)
        self.assertEqual([n.get("data-fingers") for n in nodes],
                         ["011000","011000","h00000","h00000","000000"])
        _, notes, _, _ = read_midi(self.out / "performance.mid")
        self.assertEqual([n for _,k,n in notes if k==144],[84,84,96,96,85])

    def test_dotted_quarter_tempo_and_trailing_rest(self):
        self.src.write_bytes((PROJECT / "examples/estuary.abc").read_bytes())
        img = self.compile()
        ppqn, notes, end, meta = read_midi(self.out / "performance.mid")
        self.assertEqual(end, ppqn*24)
        self.assertEqual(end-notes[-1][0], ppqn*3//2)
        self.assertEqual(int.from_bytes(meta[0x51],"big"), round(60_000_000/102))
        self.assertEqual(img.get("width"), "210mm")
        self.assertEqual(self.cli("check").returncode, 0)
        midi = self.out / "performance.mid"
        midi.write_bytes(midi.read_bytes()[:-2])
        self.assertNotEqual(self.cli("check").returncode, 0)
        self.assertIn("performance.mid", self.cli("check").stderr)

    def test_errors_located_no_partial_bundle(self):
        for tune, expected in [("D2 E2 |", "bar 1"),("A,8 |","range"),
                               ("D4 [DF]4 |", "line"),("D4> |","rhythm"),
                               ("D/0 |", "denominator"),("D4 |: D4", "repeat")]:
            with self.subTest(tune=tune):
                self.write(tune)
                r = self.cli("compile")
                self.assertNotEqual(r.returncode,0)
                self.assertIn(expected, r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                self.assertFalse(self.out.exists())

    def test_existing_bundle_is_preserved(self):
        self.write("D8|")
        self.compile()
        midi = self.out / "performance.mid"
        original = midi.read_bytes()
        self.write("E8|")
        self.assertNotEqual(self.cli("compile").returncode,0)
        self.assertEqual(midi.read_bytes(), original)

    def test_pickup_with_complement_and_default_unit(self):
        self.write("D | E4F4 | G7 |]", "M:2/4\nK:D")
        self.compile()
        ppqn, notes, end, _ = read_midi(self.out / "performance.mid")
        self.assertEqual(end, ppqn*4)
        self.assertEqual([t for t,k,_ in notes if k==144], [0,120,600,1080])

    def test_pulse_ruler_locates_dotted_eighth_and_sixteenth(self):
        self.src.write_bytes((PROJECT / "examples/estuary.abc").read_bytes())
        svg = self.compile()
        ruler = svg.find(".//s:g[@data-ruler-bar='2']", NS)
        self.assertIsNotNone(ruler)
        marks = ruler.findall("s:line[@data-pulse]", NS)
        notes = svg.findall(".//s:g[@data-duration]", NS)
        self.assertEqual([m.get("data-pulse") for m in marks],
                         ["0","1/2","1","3/2","2","5/2","3","7/2","4","9/2","5","11/2"])
        x = float(next(m.get("x1") for m in marks if m.get("data-pulse")=="3/2"))
        self.assertAlmostEqual(x,float(notes[5].get("data-x")),places=3)
        self.assertEqual([t.text for t in ruler.findall("s:text",NS)], list("123456"))

    def practice(self):
        self.src.write_bytes((PROJECT / "examples/estuary.abc").read_bytes())
        result = self.cli("practice","--bars","2-3","--bpm","45","--passes","3")
        self.assertEqual(result.returncode,0,result.stderr)

    def test_practice_repeats_midi_keeps_original_print_numbers(self):
        self.practice()
        ppqn, notes, end, meta = read_midi(self.out / "performance.mid")
        self.assertEqual(end, ppqn*18)
        self.assertEqual(int.from_bytes(meta[0x51],"big"),round(60_000_000/(45*1.5)))
        on = [(t,n) for t,k,n in notes if k==144]
        for index in (0,1,2):
            start = index*6*ppqn
            one_pass = [(t-start,p) for t,p in on if start<=t<start+6*ppqn]
            self.assertEqual(one_pass,[(0,83),(360,81),(480,83),(720,86),
                                       (1440,88),(1920,86),(2160,83),(2400,81),(2640,79)])
        root = ET.parse(self.out/"sheet-01.svg")
        self.assertEqual([g.get("data-ruler-bar") for g in root.findall(".//s:g[@data-ruler-bar]",NS)],["2","3"])
        self.assertIn("3 passes"," ".join(root.getroot().itertext()))
        self.assertEqual(self.cli("check").returncode,0)
        self.src.write_text(self.src.read_text()+"% changed after export\n")
        self.assertIn("source",self.cli("check").stderr)

    def test_invalid_exercise_does_not_publish(self):
        self.src.write_bytes((PROJECT / "examples/estuary.abc").read_bytes())
        for options in [("--bars","9-10"),("--bars","4-2"),("--bars","1","--passes","0"),
                        ("--bars","1","--bpm","0")]:
            self.assertEqual(self.cli("practice",*options).returncode,2)
            self.assertFalse(self.out.exists())

    def test_bad_recipe_has_clean_error(self):
        self.practice()
        recipe = self.out/"practice.json"
        obj = json.loads(recipe.read_text())
        obj["passes"] = True
        recipe.write_text(json.dumps(obj))
        result = self.cli("check")
        self.assertEqual(result.returncode,2)
        self.assertIn("recipe",result.stderr)
        self.assertNotIn("Traceback",result.stderr)

    def test_pickup_alignment_and_extracted_pickup(self):
        self.write("D2 | E8 | F6 |")
        result = self.cli("practice","--bars","1","--passes","2")
        self.assertEqual(result.returncode,0,result.stderr)
        ruler = ET.parse(self.out/"sheet-01.svg").find(".//s:g[@data-ruler-bar='1']",NS)
        self.assertEqual([t.text for t in ruler.findall("s:text",NS)],["4"])
        ppqn, _, end, _ = read_midi(self.out/"performance.mid")
        self.assertEqual(end,2*ppqn)

    def test_long_tune_pagination(self):
        self.write(("DEFGA Bcd | "*40).strip())
        self.compile()
        pages = sorted(self.out.glob("sheet-*.svg"))
        self.assertGreater(len(pages),1)
        self.assertEqual(sum(len(ET.parse(p).findall(".//s:g[@data-duration]",NS)) for p in pages),320)


if __name__ == "__main__":
    unittest.main()
