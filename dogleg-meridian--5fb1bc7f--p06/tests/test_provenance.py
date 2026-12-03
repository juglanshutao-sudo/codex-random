import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"

def cli(*a):
    return subprocess.run([sys.executable, "-B", str(ROOT/"dogleg.py"), *map(str,a)],
                          capture_output=True, text=True)

class PortableProvenance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.archive = Path(self.tmp.name)/"portable.json"
        p=cli("save",EX/"volve-f1.csv","--frame",EX/"volve-frame.json","-o",self.archive)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_field_archive_carries_citation_and_column_origins(self):
        d = json.loads(self.archive.read_text())
        self.assertEqual(d["format"], "dogleg-meridian/2")
        prov = d["survey"]["frame"]["provenance"]
        self.assertIn("equinor.github.io", prov["source_url"])
        self.assertIn("95", prov["source_record"])
        self.assertIn("Bayerngas", prov["attribution"])
        self.assertIn("licence-to-data-Volve", prov["rights_url"])
        self.assertEqual(set(prov["fields"]), {"md","inc_deg","azi_deg"})
        self.assertIn("azimuth_grid", prov["fields"]["azi_deg"])
        self.assertEqual(cli("query",self.archive,3505).returncode,0)
        prov["source_record"]="modified"
        self.archive.write_text(json.dumps(d))
        rejected=cli("query",self.archive,3505)
        self.assertEqual(rejected.returncode,2)
        self.assertIn("摘要",rejected.stderr)

    def test_verify_changed_source_bytes_and_read_v1(self):
        legacy=ROOT/"tests/fixtures/field-v1.json"
        orig=cli("query",legacy,3505)
        self.assertEqual(orig.returncode,0,orig.stderr)
        self.assertEqual(orig.stdout,cli("query",self.archive,3505).stdout)
        for a in (self.archive, legacy):
            p=cli("verify-source",a,EX/"volve-f1.csv")
            self.assertEqual(p.returncode,0,p.stderr)
        modified=Path(self.tmp.name)/"changed.csv"
        shutil.copyfile(EX/"volve-f1.csv",modified)
        with modified.open("ab") as f:
            f.write(b"\n")
        p=cli("verify-source",self.archive,modified)
        self.assertEqual(p.returncode,2)
        self.assertIn("SHA-256",p.stderr)
