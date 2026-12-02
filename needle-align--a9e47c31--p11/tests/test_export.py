import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from needle import align
from cli import fixed_model


class Export(unittest.TestCase):
    def run_export(self,path,*args):
        return subprocess.run([sys.executable,"-B","cli.py","export",str(path),"--source-lang","en","--target-lang","fr",*args],capture_output=True,text=True)

    def test_tmx_escapes_and_omits_empty_units(self):
        s,t=["A & B", "drop"],["C < D"]
        aligned=align(s,t,fixed_model(),[[0,1,0,1],[1,2,1,1]])
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"alignment"
            p.write_text(json.dumps(aligned))
            run=self.run_export(p)
            self.assertEqual(run.returncode,0,run.stderr)
            root=ET.fromstring(run.stdout)
            self.assertEqual(root.find("header").get("srclang"),"en")
            self.assertEqual([x.text for x in root.findall(".//seg")],["A & B","C < D"])
            self.assertEqual(root.findall(".//tuv")[1].get("{http://www.w3.org/XML/1998/namespace}lang"),"fr")
            self.assertIn("1 gap",run.stderr)

    def test_locked_only_and_threshold(self):
        for extra,expected in [([],16),(["--locked-only"],1)]:
            run=self.run_export("examples/corrected.json",*extra)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertEqual(len(ET.fromstring(run.stdout).findall(".//tu")),expected)
        self.assertEqual(self.run_export("examples/corrected.json","--min-posterior","1.1").returncode,2)
