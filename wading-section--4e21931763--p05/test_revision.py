import csv
import hashlib
import io
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from plot_section import draw
from revision import compare
from section import read_metadata, read_stations, reduce_section

ROOT = Path(__file__).resolve().parent
HAND = ROOT / "examples/hand"
DEER = ROOT / "examples/deer-creek"


def load(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def field_data(raw, meta, units="si"):
    return reduce_section(read_stations(raw), meta, units)


class RevisionTest(unittest.TestCase):
    def setUp(self):
        self.raw = (HAND / "observations.csv").read_bytes()
        self.meta = read_metadata((HAND / "section.json").read_bytes())
        self.base, self.before = field_data(self.raw, self.meta)

    def difference(self, new):
        rows, summary = field_data(new, self.meta)
        changes, report = compare(self.base, rows, self.before, summary)
        return {r["station"]:r for r in changes}, report

    def test_neighbor_and_moved_wall(self):
        moves, r = self.difference(self.raw.replace(b"W,8,",b"W,9,"))
        self.assertEqual(moves["W"]["kind"],"input")
        self.assertEqual(moves["A"]["kind"],"redistributed")
        self.assertEqual(json.loads(moves["A"]["changed_neighbors"]),["W"])
        self.assertAlmostEqual(moves["W"]["width_effect"],-.1)
        self.assertAlmostEqual(moves["A"]["width_effect"],.25)
        self.assertAlmostEqual(r["net_delta"],.15)
        self.assertLess(abs(r["closure"]),1e-14)

    def test_added_and_removed(self):
        extended = self.raw.replace(b"B,3",b"N,4,1,0.6,,0.2,,,\nB,3")
        add, r = self.difference(extended)
        self.assertEqual(add["N"]["kind"],"added")
        self.assertEqual(add["N"]["flow_before"],"")
        self.assertAlmostEqual(add["N"]["membership_effect"],.3)
        self.assertEqual(add["A"]["kind"],"redistributed")
        rows, s = field_data(extended,self.meta)
        removed, rev = compare(rows,self.base,s,self.before)
        self.assertAlmostEqual(rev["net_delta"],-r["net_delta"])
        self.assertAlmostEqual(rev["effects"]["membership_effect"],-.3)
        self.assertEqual([x["station"] for x in removed if x["kind"]=="removed"],["N"])

    def test_reversed_and_unit_reentry(self):
        records=list(csv.DictReader(io.StringIO(self.raw.decode())))
        for row in records:
            for key in ("position","depth","v02","v06","v08","vmean"):
                if row[key]:
                    row[key] = str(float(row[key])/.3048)
        buf=io.StringIO()
        writer=csv.DictWriter(buf,fieldnames=records[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(reversed(records))
        new,s = field_data(buf.getvalue().encode(),dict(self.meta,start_bank="left",units="us"))
        changes,r = compare(self.base,new,self.before,s)
        self.assertEqual(r["counts"]["unchanged"],4)
        self.assertLess(abs(r["net_delta"]),1e-13)
        self.assertNotEqual(changes[0]["source_line_before"],changes[0]["source_line_after"])

    def test_both_edits_and_reopen(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/"audit"
            cmd=[sys.executable,"-B",str(ROOT/"section.py"),str(DEER/"section.json"),str(DEER/"observations.csv"),
                 "--baseline",str(DEER/"drill.json"),str(DEER/"transcription-drill.csv"),"--out",str(out)]
            subprocess.run(cmd,check=True,capture_output=True)
            stats=json.loads((out/"summary.json").read_text())
            r=stats["revision"]
            self.assertAlmostEqual(r["net_delta"],-.00636)
            self.assertEqual(r["counts"],dict(input=2,redistributed=1,added=0,removed=0,unchanged=27))
            self.assertEqual(r["baseline_inputs"]["observations_sha256"],
                             hashlib.sha256((DEER/"transcription-drill.csv").read_bytes()).hexdigest())
            by_station={a["station"]:a for a in load(out/"changes.csv")}
            twelve=by_station["12"]
            self.assertEqual(json.loads(twelve["changed_inputs"]),["v06"])
            self.assertEqual(json.loads(twelve["changed_neighbors"]),["13"])
            self.assertAlmostEqual(float(twelve["width_effect"]),-.29046)
            self.assertAlmostEqual(float(twelve["velocity_effect"]),.0432)
            self.assertEqual(by_station["14"]["kind"],"redistributed")
            self.assertAlmostEqual(math.fsum(float(row["flow_delta"]) for row in by_station.values()),r["net_delta"])
            self.assertIn("Training baseline",(out/"revision.txt").read_text())
            self.assertIn("59.767505 -> 59.761145",(out/"revision.txt").read_text())
            text = [t.text for t in ET.parse(out/"section.svg").iter("{http://www.w3.org/2000/svg}text")]
            self.assertIn("+3.37454",text)
            self.assertIn("KEY",text)
            self.assertEqual(read_stations((DEER/"observations.csv").read_bytes())[9].x,20)
            rejected=subprocess.run(cmd,capture_output=True)
            self.assertEqual(rejected.returncode,2)

    def test_input_errors_publish_no_bundle(self):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td)
            meta=td/"section.json"
            meta.write_text(json.dumps(dict(self.meta,measurement="another run")))
            out=td/"result"
            cmd=[sys.executable,"-B",str(ROOT/"section.py"),str(meta),str(HAND/"observations.csv"),
                 "--baseline",str(HAND/"section.json"),str(HAND/"observations.csv"),"--out",str(out)]
            failed=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(failed.returncode,2)
            self.assertIn("different measurement",failed.stderr)
            self.assertFalse(out.exists())
            meta.write_text(json.dumps(dict(self.meta,start_bank="left")))
            failed=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(failed.returncode,2)
            self.assertIn("left-to-right",failed.stderr)
            self.assertFalse(out.exists())

    def test_input_notes_can_change_without_flow_change(self):
        new,r=self.difference(self.raw.replace(b"sloping bank",b"edge checked"))
        self.assertEqual(new["E"]["kind"],"input")
        self.assertEqual(r["net_delta"],0)
        self.assertEqual(new["E"]["changed_inputs"],'["note"]')

    def test_hand_plot_has_negative_axis_and_register(self):
        units=dict(flow="m³/s",length="m",area="m²")
        svg=ET.fromstring(draw(self.meta,self.base,self.before,units))
        labels=[n.text for n in svg.iter("{http://www.w3.org/2000/svg}text")]
        self.assertIn("-2",labels)
        self.assertIn("W",labels)
        self.assertIn("-0.2",labels)
        self.assertIn("+1.25",labels)


if __name__ == "__main__":
    unittest.main()
