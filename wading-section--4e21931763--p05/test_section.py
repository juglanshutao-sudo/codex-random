import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from xml.etree import ElementTree
from section import read_metadata, read_stations, reduce_section, run

ROOT = Path(__file__).parent.resolve()
HAND = ROOT / "examples/hand"
REAL = ROOT / "examples/deer-creek"


class MidsectionTest(unittest.TestCase):
    def setUp(self):
        self.data = (HAND / "observations.csv").read_bytes()
        self.meta = read_metadata((HAND / "section.json").read_bytes())

    def test_irregular_wall_reverse_and_banks(self):
        parts, s = reduce_section(read_stations(self.data), self.meta, "si")
        self.assertEqual([p["width"] for p in parts], [1, 2.5, 3, 1.5])
        self.assertEqual([p["flow"] for p in parts], [-.2, 1.25, 6, 0])
        self.assertAlmostEqual(s["net_flow"], 7.05)
        self.assertAlmostEqual(s["gross_flow"], 7.45)
        self.assertEqual((parts[0]["bank"], parts[-1]["bank"]), ("right","left"))

    def test_reverse_traverse_and_conversion(self):
        lines = self.data.splitlines()
        reversed_rows = read_stations(b"\n".join([lines[0]] + lines[:0:-1]))
        parts, s = reduce_section(reversed_rows, dict(self.meta,start_bank="left"), "us")
        self.assertEqual(parts[-1]["bank"], "right")
        self.assertAlmostEqual(s["net_flow"]*.3048**3, 7.05)

    def test_correction_propagates(self):
        a,_ = reduce_section(read_stations(self.data.replace(b"A,6", b"A,5")), self.meta, "si")
        self.assertEqual([p["width"] for p in a], [1.5, 2.5, 2.5, 1.5])

    def test_invalid_and_row_context(self):
        for orig,repl,why in [(b",0.8,",b",,","v08"),(b"B,3",b"B,6","monotonic"),
                              (b"B,3",b"A,3","duplicate"),(b",0.8,",b",nan,","finite"),
                              (b",1,wall",b",1,dry","extra velocity"),(b",0.8,",b",0.8,2","extra velocity")]:
            with self.subTest(repl=repl):
                with self.assertRaisesRegex(ValueError, "line .*"+why):
                    read_stations(self.data.replace(orig,repl))

    def test_zero_and_cancelled(self):
        rows=read_stations(self.data)
        for r in rows:
            r.mean=0
        a,s=reduce_section(rows,self.meta,"si")
        self.assertIsNone(a[1]["gross_pct"])
        self.assertIn("STILL",s["notices"][0])
        rows[0].mean=-2.5
        rows[1].mean=1
        a,s=reduce_section(rows,self.meta,"si")
        self.assertEqual(s["net_flow"],0)
        self.assertEqual(a[1]["gross_pct"],50)
        self.assertIn("CANCELLATION",s["notices"][0])

    def test_published_report_and_reopen(self):
        with tempfile.TemporaryDirectory() as td, redirect_stdout(io.StringIO()):
            out=Path(td)/"audit"
            run(REAL/"section.json",REAL/"observations.csv",out,None)
            s=json.loads((out/"summary.json").read_text())["summary"]
            self.assertAlmostEqual(s["area"],51.55)
            self.assertAlmostEqual(s["net_flow"],59.761145)
            with (out/"stations.csv").open() as io1, (REAL/"published.csv").open() as io2:
                observed=list(csv.DictReader(io1))
                refs=list(csv.DictReader(io2))
                self.assertEqual(len(observed), len(refs))
                for row,ref in zip(observed,refs):
                    self.assertEqual(row["station"],ref["station"])
                    self.assertLess(abs(float(row["flow"])-float(ref["flow_cfs"])),.0005)
            ElementTree.parse(out/"section.svg")
            with self.assertRaisesRegex(ValueError,"already exists"):
                run(REAL/"section.json",REAL/"observations.csv",out,None)

    def test_cli_error_recovery(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"record.csv"
            out=Path(td)/"out"
            cmd=[sys.executable,"-B",str(ROOT/"section.py"), str(HAND/"section.json"),str(path),"--out",str(out)]
            path.write_bytes(self.data.replace(b",0.8,",b",,"))
            invalid=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(invalid.returncode,2)
            self.assertIn("station 'B': v08",invalid.stderr)
            self.assertFalse(out.exists())
            path.write_bytes(self.data)
            subprocess.run(cmd,check=True,capture_output=True)
            self.assertTrue((out/"stations.csv").exists())


if __name__ == "__main__":
    unittest.main()
