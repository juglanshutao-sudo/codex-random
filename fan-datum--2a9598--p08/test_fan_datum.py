import contextlib
import csv
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from audit_artifacts import audit
from fan_datum import generate, measure
from fan_geometry import Board, Spec


class GeometryTests(unittest.TestCase):
    def test_custom_inputs_and_measured_octaves(self):
        board = Board(Spec(strings=7, treble=648, bass=686, neutral=9))
        for string in range(1,8):
            for k, ratio in [(0,1),(12,.5),(24,.25)]:
                m = measure(board,string,k)
                self.assertAlmostEqual(m["remaining_mm"],m["scale_mm"]*ratio)
            self.assertAlmostEqual(measure(board,string,9)["y_mm"],0)
        self.assertAlmostEqual(measure(board,1,0)["scale_mm"],648)
        self.assertAlmostEqual(measure(board,7,0)["scale_mm"],686)

    def test_equal_outer_with_taper(self):
        board = Board(Spec(treble=650,bass=650,strings=7))
        self.assertLess(measure(board,4,0)["scale_mm"],650)
        self.assertAlmostEqual(measure(board,1,7)["y_mm"],measure(board,7,7)["y_mm"])

    def test_invalid_specs(self):
        for options in [dict(strings=1),dict(strings=True),dict(neutral=25),dict(frets=0),
                        dict(bass=float("nan")),dict(treble=float("inf")),dict(bridge_spread=0),
                        dict(nut_spread=8,bridge_spread=120,nut_margin=9),
                        dict(nut_spread=8,bridge_spread=110,nut_margin=.5,treble=300,bass=1200),
                        dict(treble=100,bass=100,frets=36,end_extra=20)]:
            with self.subTest(options=options), self.assertRaises(ValueError):
                Board(Spec(**options))

    def test_index_limits(self):
        board=Board(Spec())
        for string,fret in ((0,2),(7,1),(1,-1),(1,25)):
            with self.assertRaises(ValueError):
                measure(board,string,fret)


class ExportTests(unittest.TestCase):
    def new_job(self, parent, name, spec):
        folder = Path(parent)/name
        with contextlib.redirect_stdout(io.StringIO()):
            generate(Board(spec), folder)
        return folder

    def test_export_cases(self):
        cases = [
            Spec(), Spec(treble=648,bass=648,bridge_spread=35,strings=3,neutral=24),
            Spec(treble=648,bass=648,strings=7), Spec(strings=9,treble=710,bass=630,neutral=0),
            Spec(strings=2,treble=100,bass=100,frets=1,neutral=1,end_extra=0),
            Spec(strings=16,treble=1100,bass=1250,nut_spread=71,bridge_spread=110,frets=36),
        ]
        with TemporaryDirectory() as tmp:
            for i,spec in enumerate(cases):
                with self.subTest(case=i):
                    folder=self.new_job(tmp,str(i),spec)
                    result=audit(folder)
                    self.assertEqual(result["rows"],spec.strings*(spec.frets+1))

    def test_reuse_and_protect_output(self):
        with TemporaryDirectory() as tmp:
            folder=self.new_job(tmp,"one",Spec())
            spec=Spec(**json.loads((folder/"spec.json").read_text()))
            second=self.new_job(tmp,"two",spec)
            for file in folder.iterdir():
                self.assertEqual(file.read_bytes(),(second/file.name).read_bytes())
            with self.assertRaises(ValueError):
                generate(Board(Spec(bass=800)),folder)

    def test_audit_catches_scale_and_table_errors(self):
        with TemporaryDirectory() as tmp:
            folder=self.new_job(tmp,"one",Spec())
            path=folder/"template.svg"
            original=path.read_bytes()
            tree=ET.parse(path)
            tree.getroot().set("width","200mm")
            tree.write(path)
            with self.assertRaisesRegex(ValueError,"viewBox"):
                audit(folder)
            path.write_bytes(original)
            csv_path=folder/"measurements.csv"
            with csv_path.open(newline="") as f:
                rows=list(csv.DictReader(f))
            rows[12]["from_nut_mm"]="8"
            with csv_path.open("w",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError,"geometry mismatch"):
                audit(folder)


if __name__ == "__main__":
    unittest.main()
