import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
from cord import solve


class CliTests(unittest.TestCase):
    def setUp(self):
        self.sample = json.loads(Path("examples/hem.json").read_text())

    def test_product(self):
        with tempfile.TemporaryDirectory() as folder:
            receipt = Path(folder)/"receipt.json"
            svg = Path(folder)/"stations.svg"
            subprocess.run([sys.executable,"cord.py","examples/hem.json","--json",receipt,"--svg",svg],check=True)
            self.assertEqual(receipt.read_bytes(),Path("examples/hem.receipt.json").read_bytes())
            self.assertEqual(len(ET.parse(svg).findall("{*}circle")),8)

    def test_plateau_and_duplicates(self):
        r = solve(dict(unit="m",segments=[[[1,1]]*4],stations=[0,0,1],tolerance=1))
        self.assertEqual(r["stations"][0],r["stations"][1])
        self.assertEqual(r["stations"][0]["parameters"][0]["t"],[0,1])
        self.assertEqual(r["stations"][2]["status"],"out_of_range")

    def test_budget(self):
        r = solve(self.sample,3)
        self.assertTrue(r["budget_reached"])
        self.assertFalse(r["total_certified"])
        self.assertIn("coarse",{x["status"] for x in r["stations"]})

    def test_malformed(self):
        for key,val in [("segments",[]),("segments",[[[0,0]]*4,[[1,0]]*4]),
                        ("tolerance","0"),("tolerance","nan"),("stations",[True]),("stations",["2/0"])]:
            with self.subTest(key=key,val=val), self.assertRaises(ValueError):
                solve(dict(self.sample,**{key:val}))

    def test_invalid_file(self):
        p = subprocess.run([sys.executable,"cord.py","nonexistent-example"],capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertIn("错误",p.stderr.decode())
