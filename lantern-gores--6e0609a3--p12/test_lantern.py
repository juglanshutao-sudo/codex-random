"""Black-box CLI print jobs, edge cases and intentionally damaged exports."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from assemble import assemble
from verify import verify


ROOT=Path(__file__).resolve().parent


class PressTest(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out=Path(self.temp.name)/"book"

    def run_job(self,*args):
        return subprocess.run([sys.executable,"-B",str(ROOT/"lantern.py"),"--out",str(self.out),*args],
                              capture_output=True,text=True)

    def test_two_axis_letter_join(self):
        cmd=self.run_job("--diameter","360","--gores","4","--paper","Letter","--tab","10")
        self.assertEqual(cmd.returncode,0,cmd.stderr)
        report=verify(self.out)
        self.assertEqual(report["grid"],[2,3])
        self.assertGreater(report["raster_cross_probes"],12)

    def test_readme_letter_ten_gores_header(self):
        result = self.run_job("--diameter","360","--gores","10","--tab","7",
                              "--paper","Letter","--margin","12","--overlap","14")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(verify(self.out)["grid"],[1,3])
        self.assertEqual(assemble(self.out)["absent"],0)

    def test_miniature_with_large_tabs(self):
        result=self.run_job("--diameter","40","--gores","18","--tab","18","--overlap","35","--margin","32")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(verify(self.out)["tiles"],1)
        flaps=json.loads((self.out/"layout.json").read_text())["flaps"]
        self.assertTrue(all(f["depth_mm"]<18 for f in flaps))

    def test_bad_inputs_do_not_leave_outputs(self):
        for args in [("--gores","4.5"),("--gores","0"),("--diameter","nan"),
                     ("--diameter","inf"),("--diameter","40","--gores","36"),("--overlap","-5")]:
            with self.subTest(args=args):
                result=self.run_job(*args)
                self.assertEqual(result.returncode,2)
                self.assertFalse(self.out.exists())

    def test_output_collision_and_missing_cut_detection(self):
        self.assertEqual(self.run_job().returncode,0)
        before=(self.out/"pattern.pdf").read_bytes()
        self.assertEqual(self.run_job("--diameter","400").returncode,2)
        self.assertEqual(before,(self.out/"pattern.pdf").read_bytes())
        # Shift one exported SVG cut by 2 mm in x; its PDF and JSON remain intact.
        path=self.out/"tiles"/"R1C1.svg"
        import re
        source=path.read_text()
        altered=re.sub(r'(<polyline class="cut" points=")([-.\d]+)',
                       lambda m: m[1]+str(float(m[2])+2),source,count=1)
        self.assertNotEqual(source,altered)
        path.write_text(altered)
        with self.assertRaisesRegex(ValueError,"SVG x transform"):
            verify(self.out)


if __name__=="__main__":
    unittest.main(verbosity=2)
