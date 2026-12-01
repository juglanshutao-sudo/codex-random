import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from read_midi import read_midi

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/rehearsal.musicxml"


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name) / "exports"

    def cli(self, *args):
        return subprocess.run([sys.executable, ROOT / "choir.py", *args], capture_output=True, text=True)

    def export(self, infile=EXAMPLE, *extra):
        return self.cli("export", infile, self.directory, *extra)

    def mutate(self, old, new):
        source = EXAMPLE.read_text()
        self.assertIn(old, source)
        path = Path(self.tmp.name) / "test.musicxml"
        path.write_text(source.replace(old, new, 1))
        return path

    def test_inspect(self):
        result = self.cli("inspect", EXAMPLE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("入拍", result.stdout)
        self.assertIn("P1", result.stdout)
        self.assertIn("合唱", result.stdout)

    def test_hand_counted_performance(self):
        result = self.export()
        self.assertEqual(result.returncode, 0, result.stderr)
        paths = sorted(self.directory.glob("*.mid"))
        self.assertEqual(len(paths), 3)
        targets = [
            [(0,"on",72),(480,"off",72),(480,"on",74),(480,"on",77),(960,"off",77),
             (1440,"off",74),(1440,"on",76),(2880,"off",76),(2880,"on",76),(3360,"off",76)],
            [(960,"on",58),(2400,"off",58),(2400,"on",57),(2560,"off",57)],
            [(0,"on",55),(480,"off",55),(480,"on",60),(2400,"off",60)]]
        for path, expected in zip(paths, targets):
            ppq, events = read_midi(path)
            self.assertEqual(ppq, 480)
            self.assertEqual([e for e in events if e[1] in ("on","off")], expected)
            self.assertEqual([e for e in events if e[1] == "tempo"], [(0,"tempo",500000),(2400,"tempo",1000000)])
            self.assertEqual(events[-1], (4320,"end",0))
        with (self.directory / "timeline.csv").open() as file:
            rows = list(csv.DictReader(file))
        self.assertEqual([(r["measure"],r["start_quarters"],float(r["start_seconds"]),r["rehearsal"])
                          for r in rows], [("0","0",0,"起"),("1","1",0.5,"A"),("2","5",2.5,"B")])

    def test_select_and_protect_existing_output(self):
        result = self.export(EXAMPLE, "--lane", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(list(self.directory.glob("*.mid"))), 1)
        self.assertEqual(self.export().returncode, 2)
        self.assertEqual(len(list(self.directory.glob("*.mid"))), 1)

    def test_measure_inner_marker(self):
        path = self.mutate("<rehearsal>A</rehearsal></direction-type>",
                           "<rehearsal>A</rehearsal></direction-type><offset>2</offset>")
        result = self.export(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        with (self.directory / "timeline.csv").open() as file:
            row = next(r for r in csv.DictReader(file) if r["rehearsal"] == "A")
        self.assertEqual((row["start_quarters"],float(row["start_seconds"])), ("2",1.0))

    def test_reject_navigation_without_partial_files(self):
        path = self.mutate("</measure>", '<barline><repeat direction="backward"/></barline></measure>')
        result = self.export(path)
        self.assertEqual(result.returncode, 2)
        self.assertIn("repeat", result.stderr)
        self.assertFalse(self.directory.exists())

    def test_broken_tie(self):
        path = self.mutate('<tie type="start"/>', "")
        result = self.export(path)
        self.assertEqual(result.returncode, 2)
        self.assertIn("tie", result.stderr)

    def test_invalid_lane(self):
        self.assertEqual(self.export(EXAMPLE, "--lane", "8").returncode, 2)
        self.assertFalse(self.directory.exists())

    def test_no_input(self):
        result = self.export(Path(self.tmp.name)/"missing")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)

    def test_open_score_with_dotted_metronome(self):
        result = self.export(ROOT / "examples/open-score.musicxml")
        self.assertEqual(result.returncode, 0, result.stderr)
        paths = sorted(self.directory.glob("*.mid"))
        self.assertEqual(len(paths), 2)
        _, events = read_midi(paths[0])  # Part A first in stable lane order
        self.assertEqual(events, [(0,"tempo",666667),(1440,"on",60),(2160,"off",60),
                                  (2160,"on",62),(2880,"off",62),(2880,"end",0)])
        with (self.directory / "timeline.csv").open() as file:
            self.assertAlmostEqual(float(list(csv.DictReader(file))[1]["start_seconds"]), 2.000001)

    def test_score_timewise(self):
        p = Path(self.tmp.name) / "timewise.xml"
        p.write_text("<score-timewise/>")
        result = self.export(p)
        self.assertIn("score-partwise", result.stderr)
        self.assertFalse(self.directory.exists())

    def write_bar(self, divisions, notes):
        path = Path(self.tmp.name) / "edges.musicxml"
        path.write_text(f'<score-partwise version="4.0"><part-list><score-part id="P">'
                        f'<part-name>Keys</part-name></score-part></part-list><part id="P">'
                        f'<measure number="1" implicit="yes"><attributes><divisions>{divisions}</divisions>'
                        f'<staves>2</staves></attributes>{notes}</measure></part></score-partwise>')
        return path

    @staticmethod
    def pitched(step, staff, voice=1, chord=False):
        flag = "<chord/>" if chord else ""
        return (f"<note>{flag}<pitch><step>{step}</step><octave>4</octave></pitch><duration>1</duration>"
                f"<voice>{voice}</voice><staff>{staff}</staff></note>")

    def test_cross_staff_chord(self):
        notes = (self.pitched("A",2) + self.pitched("C",2,chord=True) +
                 self.pitched("E",1,chord=True) + self.pitched("G",1,chord=True))
        result = self.export(self.write_bar(1,notes))
        self.assertEqual(result.returncode, 0, result.stderr)
        with (self.directory/"lanes.csv").open() as file:
            lanes = list(csv.DictReader(file))
        self.assertEqual([(r["part"],r["staff"],r["voice"]) for r in lanes], [("P","1","1"),("P","2","1")])
        for row, pitches in zip(lanes, [(64,67),(60,69)]):
            ppq, events = read_midi(self.directory / row["file"])
            self.assertEqual(ppq, 480)
            self.assertEqual(events, [(0,"tempo",500000), *( (0,"on",p) for p in pitches),
                                      *( (480,"off",p) for p in pitches), (480,"end",0)])

    def test_chord_cannot_steal_another_voices_onset(self):
        notes = self.pitched("C",2) + self.pitched("F",1,voice=2,chord=True)
        result = self.export(self.write_bar(1,notes))
        self.assertEqual(result.returncode, 2)
        self.assertIn("chord", result.stderr)

    def test_exact_ppq_fallback(self):
        result = self.export(self.write_bar(71, self.pitched("C",1)))
        self.assertEqual(result.returncode, 0, result.stderr)
        ppq, events = read_midi(self.directory / "lane-001.mid")
        self.assertEqual(ppq, 71)
        self.assertEqual(events, [(0,"tempo",500000),(0,"on",60),(1,"off",60),(1,"end",0)])

    def test_inexpressible_ppq(self):
        result = self.export(self.write_bar(32768, self.pitched("C",1)))
        self.assertEqual(result.returncode, 2)
        self.assertIn("precision",result.stderr)
        self.assertFalse(self.directory.exists())

    def test_rehearse_final_bar_rearticulates_sustained_note(self):
        result = self.export(EXAMPLE, "--bars", "3-3", "--lane", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        _, events = read_midi(self.directory / "lane-001.mid")
        self.assertEqual(events, [(0,"tempo",1000000), (0,"on",76), (480,"off",76),
                                  (480,"on",76),(960,"off",76),(1920,"end",0)])
        with (self.directory/"timeline.csv").open() as file:
            rows = list(csv.DictReader(file))
        self.assertEqual([(r["measure"],r["start_quarters"],r["start_seconds"],r["rehearsal"])
                          for r in rows], [("2","0","0.000000","B")])

    def test_rehearse_middle_bar_excludes_next_tempo(self):
        result = self.export(EXAMPLE, "--bars","2-2", "--lane","1")
        self.assertEqual(result.returncode, 0, result.stderr)
        _, events = read_midi(self.directory/"lane-001.mid")
        self.assertEqual([e for e in events if e[1]=="tempo"], [(0,"tempo",500000)])
        self.assertEqual(events[-2:],[(1920,"off",76),(1920,"end",0)])

    def test_reject_invalid_bar_range(self):
        result = self.export(EXAMPLE,"--bars","0-9")
        self.assertEqual(result.returncode, 2)
        self.assertIn("1 through 3",result.stderr)
        self.assertFalse(self.directory.exists())

    def test_inspect_measures_including_pickup(self):
        result = self.cli("inspect",EXAMPLE,"--measures")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("POSITION\tMEASURE\tSTART_QUARTERS\n1\t0\t0\n2\t1\t1\n3\t2\t5", result.stdout)
