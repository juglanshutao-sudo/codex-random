"""Regression for northward decay with subpixel east and down components."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import demag

SAMPLE = b"""specimen,method,step,x_north,y_east,z_down,quality,reason
unit,AF_mT,0,4,-2e-18,0,good,
unit,AF_mT,1,3,-1.5e-18,0,good,
unit,AF_mT,2,1,-5e-19,0,good,
"""


class NearNorthTest(unittest.TestCase):
    def test_declination_bin(self):
        result = demag.fit(demag.measurements(SAMPLE, "unit"), 0, 2, {})
        self.assertEqual(result["dec_deg"], 0.0)

    def test_chart_and_report_reopen(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "near.csv"
            source.write_bytes(SAMPLE)
            output = folder / "export"
            env = dict(os.environ, MPLCONFIGDIR=str(folder/"mpl"), XDG_CACHE_HOME=str(folder/"cache"))
            run = subprocess.run([sys.executable, "-B", str(ROOT/"demag.py"), str(source),
                                  "--specimen", "unit", "--window", "0", "2", "--out", str(output)],
                                 capture_output=True, text=True, env=env)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads((output/"fit.json").read_text())["fit"]["n"], 3)
            svg = ET.parse(output/"zijderveld.svg").getroot()
            self.assertTrue(svg.tag.endswith("}svg"))
            self.assertTrue(svg.get("viewBox"))


if __name__ == "__main__":
    unittest.main()
