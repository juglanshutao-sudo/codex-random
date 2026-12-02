import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from epw_gaps import FIELDS, STATES, audit, period_axis

HERE = Path(__file__).resolve().parent
INPUT = HERE / "examples/month-seam.epw"
ALL = range(1, 13)


def modified(change):
    rows = list(csv.reader(INPUT.read_text().splitlines()))
    change(rows)
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(rows)
    return buf.getvalue().encode()


class WeatherAudit(unittest.TestCase):
    def test_manual_oracle(self):
        r = audit(INPUT.read_bytes(), ["dry_bulb", "wind_speed", "global_horizontal"], ALL)
        self.assertEqual(r["source"]["expected_hours"], 48)
        actual = [(i["kind"], i["field"], i["start"], i["end"], i["hours"],
                   i["start_lines"], i["end_lines"]) for i in r["issues"]]
        self.assertEqual(actual, [
            ("absent", None, "02/01 H02", "02/01 H02", 1, [], []),
            ("duplicate", None, "02/01 H04", "02/01 H04", 1, [35, 36], [35, 36]),
            ("sentinel", "dry_bulb", "01/31 H23", "02/01 H01", 3, [31], [33]),
            ("blank", "wind_speed", "02/01 H07", "02/01 H07", 1, [39], [39]),
            ("sentinel", "global_horizontal", "02/01 H03", "02/01 H03", 1, [34], [34])])
        self.assertEqual([r["issues"][0][k] for k in ("previous_lines","next_lines")], [[33],[34]])
        self.assertEqual([d["values"]["dry_bulb"] for d in r["duplicates"][0]["records"]], ["16","99.9"])
        self.assertEqual([m["ok"] for m in r["monthly"]], [22,21,24,21,24,21])
        for m in r["monthly"]:
            self.assertEqual(sum(m[k] for k in STATES),m["expected"])

    def test_filter_clips_runs(self):
        r = audit(INPUT.read_bytes(), ["dry_bulb"], [2])
        self.assertEqual(r["issues"][-1]["start"],"02/01 H01")
        self.assertEqual(r["issues"][-1]["hours"],1)
        self.assertEqual(len(r["monthly"]),1)
        with self.assertRaisesRegex(ValueError,"intersect"):
            audit(INPUT.read_bytes(),["dry_bulb"],[12])

    def test_calendar(self):
        self.assertEqual(len(period_axis("12/31","1/1",False)),48)
        self.assertEqual(len(period_axis("2/28","3/1",True)),72)
        self.assertEqual(len(period_axis("2/28","3/1",False)),48)
        self.assertEqual(len(period_axis("3/1","2/29",True)),8784)
        with self.assertRaisesRegex(ValueError,"invalid date"):
            period_axis("2/29","3/1",False)

    def test_blank_period(self):
        r = audit(modified(lambda rows: rows.__delitem__(slice(8,None))),["wind_speed"], ALL)
        self.assertEqual(len(r["issues"]),1)
        self.assertEqual(r["issues"][0]["hours"],48)
        self.assertEqual([m["coverage_pct"] for m in r["monthly"]],[0,0])

    def test_boundaries(self):
        s = FIELDS["dry_bulb"].status
        self.assertEqual([s(k) for k in ["99.9","100","70","-70","0","-2","nan","","oops"]],
                         ["sentinel","sentinel","invalid","invalid","ok","ok","invalid","blank","invalid"])
        self.assertEqual([FIELDS["direct_normal"].status(k) for k in ["0","-1","10000"]],
                         ["ok","invalid","sentinel"])

    def test_original_ascii_numbers(self):
        s = FIELDS["dry_bulb"].status
        self.assertEqual([s(x) for x in ["1_2", "１２", "١٢", "0x2", "1e", "-.5e+1", "+2."]],
                         ["invalid"] * 5 + ["ok"] * 2)
        for value in ("0_2", "２", "٢"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "line 9"):
                audit(modified(lambda rows: rows[8].__setitem__(3, value)), ["dry_bulb"], ALL)

    def test_strict_physical_lines(self):
        template = INPUT.read_bytes().replace(b"Original synthetic", b"Original\x85synthetic")
        for sep in (b"\n", b"\r", b"\r\n"):
            with self.subTest(sep=sep):
                report = audit(template.replace(b"\n", sep), ["dry_bulb"], ALL)
                self.assertEqual(report["source"]["input_rows"], 48)
                self.assertEqual(report["issues"][-1]["start_lines"], [31])
                self.assertEqual(report["issues"][-1]["end_lines"], [33])

    def test_ranked_repair_sheet(self):
        fields = ["dry_bulb", "global_horizontal", "wind_speed"]
        sheet = list(csv.DictReader(io.StringIO(audit(INPUT.read_bytes(), fields, ALL, repairs=True))))
        self.assertEqual([r["slot"] for r in sheet],
                         ["01/31 H23", "01/31 H24", "02/01 H01", "02/01 H02",
                          "02/01 H04", "02/01 H03", "02/01 H07"])
        self.assertEqual([int(r["window_rank"]) for r in sheet], [1,1,1,2,3,4,5])
        self.assertEqual([int(r["window_affected_field_hours"]) for r in sheet], [3,3,3,3,3,1,1])
        self.assertEqual([sheet[3][k] for k in ("previous_lines","next_lines")], ["33","34"])
        values = json.loads(sheet[4]["source_rows_json"])
        self.assertEqual([(r["line"],r["raw"]["dry_bulb"]) for r in values], [(35,"16"),(36,"99.9")])
        # With only wind selected in January the downloadable sheet still has its schema.
        clean = audit(INPUT.read_bytes(), ["wind_speed"], [1], repairs=True)
        self.assertEqual(len(clean.splitlines()), 1)
        self.assertIn("window_rank", clean)

    def test_month_selection_splits_windows(self):
        # A December-to-February declared cycle with no input rows: omitting January
        # must yield separate windows for each selected month, in chronological tie order.
        def blank(rows):
            rows[7][5:] = ["12/31", "2/1"]
            del rows[8:]
        data = modified(blank)
        r = list(csv.DictReader(io.StringIO(audit(data, ["wind_speed"], [12,2], repairs=True))))
        self.assertEqual([(r[i]["window_rank"],r[i]["window_hours"]) for i in (0,24)],
                         [("1","24"),("2","24")])
        self.assertEqual([r[i]["slot"] for i in (0,24)],["12/31 H01","02/01 H01"])
        self.assertTrue(all(not row["previous_lines"] and not row["next_lines"] for row in r))

    def test_unsorted(self):
        def swap(rows):
            rows[8],rows[9] = rows[9],rows[8]
        r = audit(modified(swap),["dry_bulb"],ALL)
        self.assertEqual(r["file_order_reversals"][0]["line"],10)
        self.assertEqual(r["monthly"][0]["ok"],22)

    def test_format_diagnostics(self):
        for row,col,value,error in [(7,1,"2","one DATA PERIOD"),(7,2,"4","hourly"),
                                    (4,1,"?","leap"),(8,3,"0","line 9"),(8,4,"30","minute"),
                                    (7,5,"2/1/2002","M/D"),(0,0,"wrong","LOCATION")]:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError,error):
                audit(modified(lambda rows: rows[row].__setitem__(col,value)), ["wind_speed"],ALL)
        with self.assertRaisesRegex(ValueError,"35 EPW columns"):
            audit(modified(lambda rows: rows[8].pop()),["wind_speed"],ALL)

    def test_cli_roundtrip_and_protected_output(self):
        with tempfile.TemporaryDirectory() as folder:
            src=Path(folder)/"input.epw"
            out=Path(folder)/"result.json"
            src.write_bytes(INPUT.read_bytes())
            cmd=[sys.executable,"-B",str(HERE / "epw_gaps.py"),str(src)]
            result=subprocess.run(cmd+["--months","2","--fields","wind_speed","--format","json","-o",str(out)],
                                  capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(out.read_text())["monthly"][0]["blank"],1)
            old=out.read_bytes()
            for extra in [["--months","23","-o",str(out)],["--fields","bad","-o",str(out)],["-o",str(src)]]:
                result=subprocess.run(cmd+extra,capture_output=True)
                self.assertEqual(result.returncode,2)
                self.assertNotIn(b"Traceback",result.stderr)
            self.assertEqual(out.read_bytes(),old)
            self.assertEqual(src.read_bytes(),INPUT.read_bytes())
