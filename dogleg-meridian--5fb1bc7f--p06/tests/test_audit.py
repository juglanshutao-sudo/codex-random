import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from test_provenance import ROOT, EX, cli

CONTROLS = EX/"controls"
BASIS = CONTROLS/"volve-grid-frame.json"

class AuditControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)

    def audit(self, controls=None, basis=BASIS, limit="0.00001", extra=()):
        return cli("audit",EX/"volve-f1.csv","--frame",EX/"volve-frame.json",
                   "--controls",controls or CONTROLS/"volve-grid.csv",
                   "--control-frame",basis,"--limit",limit,*extra)

    def test_five_published_controls_and_single_east_outlier(self):
        clean = self.audit()
        self.assertEqual(clean.returncode,0,clean.stderr)
        rows = list(csv.DictReader(io.StringIO(clean.stdout)))
        self.assertEqual(len(rows),5)
        self.assertTrue(all(r["status"]=="pass" and float(r["distance"])<1e-6 for r in rows))
        bad = self.audit(CONTROLS/"volve-east-shift.csv",limit=".01")
        self.assertEqual(bad.returncode,3,bad.stderr)
        bad_rows = [r for r in csv.DictReader(io.StringIO(bad.stdout)) if r["status"]=="exceeds"]
        self.assertEqual(len(bad_rows),1)
        r=bad_rows[0]
        self.assertEqual((r["control_id"],float(r["md"]),r["from_station"],r["to_station"]),
                         ("F1-97",3580.5,"2","3"))
        self.assertAlmostEqual(float(r["delta_east"]),.05,delta=1e-6)
        self.assertAlmostEqual(float(r["distance"]),.05,delta=1e-6)

    def test_each_basis_mismatch_has_name_and_preserves_report(self):
        original=json.loads(BASIS.read_text())
        output=self.dir/"report.csv"
        output.write_text("previous")
        for k,v in dict(length_unit="ft",north_reference="true",horizontal_datum="other origin",
                        md_datum="other MD",vertical_datum="other level").items():
            basis=self.dir/"frame.json"
            basis.write_text(json.dumps({**original,k:v}))
            p=self.audit(basis=basis,extra=("-o",output))
            self.assertEqual(p.returncode,2)
            self.assertIn(k,p.stderr)
            self.assertEqual(output.read_text(),"previous")

    def test_analytic_interior_and_inclusive_3d_limit(self):
        frame={**json.loads((EX/"volve-frame.json").read_text()),"tie_north":0,"tie_east":0,"tie_tvd":0}
        f=self.dir/"frame.json"; f.write_text(json.dumps(frame))
        path=self.dir/"straight.csv"
        path.write_text("md,inc_deg,azi_deg\n0,0,0\n100,0,120\n")
        c=self.dir/"controls.csv"
        c.write_text("control_id,md,north,east,tvd\nmid,50,3,4,50\n")
        for limit,code in [(5,0),(4,3)]:
            p=cli("audit",path,"--frame",f,"--control-frame",BASIS,"--controls",c,"--limit",limit)
            self.assertEqual(p.returncode,code,p.stderr)
            r=next(csv.DictReader(io.StringIO(p.stdout)))
            self.assertEqual([float(r[k]) for k in ("delta_north","delta_east","delta_tvd","distance")],
                             [3,4,0,5])
            self.assertEqual((r["kind"],float(r["fraction"])),("interpolated",0.5))

    def test_reject_incomplete_control_tables_and_unframed_legacy(self):
        ctrl=self.dir/"controls.csv"
        for text in ("","control_id,md,north,east,tvd\n","control_id,md,north,east,tvd\nx,3580,0,NaN,0\n",
                     "control_id,md,north,east,tvd\nx,3580,0,4,5\ny,5000,0,0,0\n"):
            ctrl.write_text(text)
            p=self.audit(ctrl)
            self.assertEqual(p.returncode,2)
            self.assertEqual(p.stdout,"")
        p=cli("audit",ROOT/"tests/fixtures/field-v1.json","--controls",CONTROLS/"volve-grid.csv",
              "--control-frame",BASIS,"--limit",1)
        self.assertEqual(p.returncode,2)
        self.assertIn("horizontal_datum",p.stderr)
