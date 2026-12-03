import csv
import io
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from serial_runs import analyze

HERE = Path(__file__).parent
def run(*args):
    return subprocess.run([sys.executable, str(HERE / "serial_runs.py"), *map(str, args)],
                          text=True, capture_output=True)

def custom(inputs):
    r = ET.Element("record")
    for tag, ind, pairs in inputs:
        f = ET.SubElement(r, "datafield", tag=tag, ind1="4", ind2=ind)
        for part in pairs:
            ET.SubElement(f, "subfield", code=part[0]).text = part[1:]
    return analyze(r, 1, "")

cap = ("853", "0", ["81", "av.", "bno.", "i(year)", "j(month)"])
def item(link, *vals, ind="1"):
    return ("863", ind, ["8"+link, *vals])

class Runs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample = HERE / "examples/desk.xml"

    def selected(self, rid):
        p = run(self.sample, "--record", rid, "--format", "csv")
        self.assertEqual(p.returncode, 0, p.stderr)
        return list(csv.DictReader(io.StringIO(p.stdout)))

    def test_scctp(self):
        out = run(HERE / "examples/scctp.xml")
        self.assertEqual(out.returncode, 0)
        self.assertIn("v.3:no.1(1999:June)", out.stdout)

    def test_break(self):
        data = self.selected("LOC-BREAK")
        self.assertEqual([(r["状态"], r["显示"]) for r in data], [
            ("持有（压缩）", "v.5-7(1962-1965)"), ("未出版", "v.8-9(1966-1967)"),
            ("馆藏缺口", "v.10-11"), ("持有（压缩）", "v.12-14(1970-1972)")])
        self.assertEqual(data[2]["来源"], "863@3 + 863@4 + 853@1")

    def test_sequence_links_and_privacy(self):
        data = self.selected("DESK-SYN")
        self.assertEqual([r["显示"] for r in data[:4]], ["v.6:no.2(2025:Feb.)", "v.6:no.10(2025:Oct.)",
                      "秋季合刊（外借前查册）", "pt.4(2025)"])
        self.assertEqual([r["状态"] for r in data[4:]], ["待核", "待核"])
        self.assertNotIn("本地内部备注", str(data))
        self.assertEqual(data[0]["公开说明"], "阅览室保存")

    def test_text_scopes_and_breaks(self):
        text = self.selected("LOC-TEXT")
        self.assertEqual([r["状态"] for r in text], ["持有（逐项）","馆藏缺口","文字馆藏","馆藏缺口","持有（逐项）"])
        self.assertEqual(text[2]["显示"], "no.56(2003:Dec./2004:Jan.)")
        glob = self.selected("LOC-TEXT-ALL")
        self.assertEqual(len(glob), 1)
        self.assertEqual(glob[0]["公开说明"], "Some issues lost")

    def test_year_only_and_raw_ranges(self):
        self.assertEqual(self.selected("DP09-YEAR")[0]["显示"], "1964-1981")
        self.assertEqual(custom([cap,item("1.1","i1999","j06")])[0][3], "1999:June")
        self.assertEqual(custom([cap,item("1.1","a1-","i1973-",ind="0")])[0][3], "v.1-(1973-)")

    def test_nongap_and_unknown_bounds(self):
        rows = custom([cap,item("1.1","a4","b3","wn"),item("1.2","a7","b1")])
        self.assertEqual(rows[1][2], "非馆藏缺口")
        self.assertIn("卷期未定", rows[1][3])
        self.assertIn("编号不连续", rows[1][6])
        rows = custom([cap,item("1.1","a5","wg")])
        self.assertEqual(rows[-1][2],"待核")

    def test_no_invented_gaps(self):
        rows = custom([cap,item("1.1","a1"),item("1.2","a100")])
        self.assertEqual(len(rows),2)

    def test_invalid_input(self):
        self.assertEqual(run(self.sample, "--record","ABSENT").returncode,2)
        self.assertEqual(run(HERE / "README.md").returncode,2)
        self.assertEqual(run(HERE / "absent.xml").returncode,2)

    def test_ambiguous_and_unsupported(self):
        for inputs in ([cap, cap,item("1.1","a1")],[cap,item("1.2","a1"),item("1.02","a2")],
                        [cap,item("1.1","a1","c4")],[cap,item("1.1","a1","a2")],
                        [cap,item("1.1","a1","i2000","j00")],[cap,item("1.xx","a1")]):
            with self.subTest(inputs=inputs):
                self.assertTrue(all(row[2]=="待核" for row in custom(inputs)))

    def test_overlapping_and_repeated_group_text(self):
        fs = [cap,item("1.1","a1",ind="2"),item("2.1","a5",ind="3")]
        multi = ("866","1",["81","82","a两种编号的综合声明"])
        self.assertEqual([r[3] for r in custom(fs+[multi])], ["两种编号的综合声明"])
        conflict = ("866","1",["80","a另一记录级说明"])
        self.assertTrue(all(r[2]=="待核" for r in custom(fs+[multi,conflict])))


if __name__ == "__main__":
    unittest.main()
