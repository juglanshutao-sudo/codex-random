import unittest
from tower import compose
from test_composer import score


class Announcements(unittest.TestCase):
    def test_art_classroom_warning_and_effect(self):
        trace, _ = compose(score("classroom"))
        self.assertEqual([(r, s.say, s.say_place, s.row[1]) for r, s in enumerate(trace) if s.say],
                         [(10,"single",2,"1"), (22,"bob",2,"1"), (34,"single",2,"1")])
        self.assertEqual([(r,s.call) for r,s in enumerate(trace) if s.call],
                         [(12,"single"), (24,"bob"), (36,"single")])

    def test_no_assumed_warning(self):
        doc = score("classroom")
        del doc["methods"]["PB"]["announce"]
        self.assertFalse(any(s.say for s in compose(doc)[0]))
        doc["methods"]["PB"]["announce"] = {"rows_before":1, "place":4}
        doc["touch"][0].pop("call")
        self.assertEqual([(i, s.say_place) for i,s in enumerate(compose(doc)[0]) if s.say], [(23,4),(35,4)])

    def test_bad_announcement(self):
        for before, place in [(0,2), (12,2), (1,7), (1,False)]:
            doc = score("classroom")
            doc["methods"]["PB"]["announce"] = {"rows_before": before, "place": place}
            with self.subTest(before=before,place=place), self.assertRaises(ValueError):
                compose(doc)

class Practice(unittest.TestCase):
    def test_treble_hunt_path(self):
        from tower import practice_sheet
        lines = practice_sheet(compose(score("classroom"))[0], "1").splitlines()[1:]
        places = [int(s.split("\t")[5]) for s in lines]
        self.assertEqual(places, [1]+[2,3,4,5,6,6,5,4,3,2,1,1]*3)
        self.assertEqual(lines[10].split("\t")[8:11], ["single","2",""])

    def test_saved_follow_via_cli(self):
        import subprocess, sys, tempfile
        from pathlib import Path
        from test_composer import BASE
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"bundle"
            cmd = [sys.executable, "-B", str(BASE/"tower.py"), "render",
                   str(BASE/"examples/classroom.json"), str(dest), "--follow"]
            for invalid in ("7","10",""):
                p = subprocess.run([*cmd, invalid],capture_output=True)
                self.assertEqual(p.returncode, 2)
                self.assertFalse(dest.exists())
            p = subprocess.run([*cmd, "6"], capture_output=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            sample = BASE/"examples/classroom"
            for path in sample.iterdir():
                self.assertEqual((dest/path.name).read_bytes(), path.read_bytes())
