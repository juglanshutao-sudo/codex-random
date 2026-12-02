import contextlib
import io
import json
import unittest

from keybed import main


class Cli(unittest.TestCase):
    path = "examples/forge-bells.sfz"

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main(argv)
        return rc,out.getvalue(),err.getvalue()

    def probe(self,k,v,*args):
        rc,out,_ = self.run_cli("probe", self.path, k, v, "--format","json",*args)
        self.assertEqual(rc,0)
        return json.loads(out)["rectangles"][0]

    def test_walkthrough(self):
        self.assertEqual(self.probe("D4","71")["status"],"single")
        self.assertEqual(self.probe("D4","72")["status"],"gap")
        self.assertEqual(self.probe("F4","100")["definite"],[4,5])
        self.assertEqual(self.probe("C5","82")["possible"],[6,7,8])
        r = self.probe("C5","82","--strike","2","--cc","64=127")
        self.assertEqual(r["definite"],[7,8])
        self.assertEqual(self.probe("D4","72","--event","release")["definite"],[9])

    def test_bad_args_no_stdout(self):
        for args in [("D4","0"),("H4","64"),("D4","64","--cc","64=128"),("D4","72","--rand","1")]:
            rc,out,err = self.run_cli("probe",self.path,*args)
            self.assertEqual((rc,out),(2,""))
            self.assertIn("keybed:",err)
