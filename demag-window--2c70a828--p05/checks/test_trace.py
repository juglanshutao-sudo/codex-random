"""Verify both exported projections against source rows, including repeated levels."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = "{http://www.w3.org/2000/svg}"


class TraceTest(unittest.TestCase):
    def test_point_identifiers_table_and_compound_exclusions(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "repeat.csv"
            with (ROOT/"examples/eba24a.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            rows.insert(7, {**rows[6], "quality":"bad", "reason":"instrument, repeat"})
            with source.open("w",newline="") as stream:
                writer = csv.DictWriter(stream,fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            out = folder/"bundle"
            run = subprocess.run([sys.executable,"-B",str(ROOT/"demag.py"),str(source),
                                  "--specimen","eba24a","--window","20","80",
                                  "--exclude","9=repeat <ignored>","--exclude","2=outside too",
                                  "--out",str(out)],capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stderr)
            report = json.loads((out/"fit.json").read_text())
            with (out/"points.csv").open() as stream:
                traces = list(csv.DictReader(stream))
            self.assertEqual(len(traces),14)
            self.assertEqual(len(report["fit"]["rows"]),7)
            self.assertEqual(traces[7]["status"],"excluded")
            self.assertEqual(traces[7]["manual_reason"],"repeat <ignored>")
            self.assertEqual(traces[7]["source_note"],"instrument, repeat")
            self.assertEqual(traces[0]["window_excluded"],"yes")
            self.assertEqual(traces[0]["manual_reason"],"outside too")
            svg = ET.parse(out/"zijderveld.svg")
            points = [el for el in svg.iter() if el.get("id","").startswith("point-")]
            self.assertEqual(len(points),28)
            for original, row in zip(rows,traces):
                self.assertEqual(float(row["north"]),float(original["x_north"]))
                self.assertEqual(float(row["west"]),-float(original["y_east"]))
                self.assertEqual(float(row["up"]),-float(original["z_down"]))
                for projection in ("H","V"):
                    el = svg.find(f".//*[@id='point-{projection}-r{row['csv_row']}']")
                    self.assertIn(f"CSV row {row['csv_row']} |",el.find(NS+"title").text)
                    self.assertIn(row["status"],el.get("aria-label"))
            bad = svg.find(".//*[@id='point-H-r9']").get("aria-label")
            self.assertIn("quality: instrument, repeat",bad)
            self.assertIn("manual: repeat <ignored>",bad)


if __name__=="__main__":
    unittest.main()
