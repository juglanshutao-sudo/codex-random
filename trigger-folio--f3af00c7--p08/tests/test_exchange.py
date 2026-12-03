import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from folio import run

BASE = Path(__file__).resolve().parents[1]


class Exchange(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.export = self.base/"export"
        self.cfg, self.dat = [BASE/"examples"/f"relay.{ext}" for ext in ("cfg","dat")]
        run(self.cfg,self.dat,".25",".25","nominal",self.export)

    def reopen(self, *args):
        return subprocess.run([sys.executable, str(BASE/"reopen.py"),str(self.export), *map(str,args)],
                              cwd=self.base, text=True, capture_output=True)

    def test_recipient_with_only_two_files(self):
        isolated = self.base/"received"
        isolated.mkdir()
        for name in ("window.json","waveform.csv"):
            shutil.copyfile(self.export/name, isolated/name)
        shutil.rmtree(self.export)
        self.export = isolated
        r = self.reopen()
        self.assertEqual(r.returncode,0,r.stderr)
        for expected in ("nominal","Trip","6 A","0.9 kV","1/4"):
            self.assertIn(expected,r.stdout)

    def test_substituted_csv(self):
        alt = self.base/"alt.dat"
        alt.write_text(self.dat.read_text().replace("4,1251,32","4,1251,40000"))
        run(self.cfg,alt,".25",".25","nominal",self.base/"alt")
        original = json.loads((self.export/"window.json").read_text())["sha256"]
        other = json.loads((self.base/"alt/window.json").read_text())["sha256"]
        self.assertEqual(original["cfg"],other["cfg"])
        self.assertNotEqual(original["dat"],other["dat"])
        self.assertNotEqual(original["waveform.csv"],other["waveform.csv"])
        shutil.copyfile(self.base/"alt/waveform.csv",self.export/"waveform.csv")
        r = self.reopen()
        self.assertEqual(r.returncode,2)
        self.assertIn("waveform.csv SHA-256 mismatch",r.stderr)
        self.assertFalse(r.stdout)

    def test_csv_bit_flip(self):
        path = self.export/"waveform.csv"
        old = path.read_bytes()
        changed = old.replace(b",32,ok",b",33,ok")
        self.assertEqual(sum((a^b).bit_count() for a,b in zip(old,changed)),1)
        path.write_bytes(changed)
        self.assertIn("waveform.csv SHA-256 mismatch",self.reopen().stderr)

    def test_changed_metadata(self):
        path = self.export/"window.json"
        meta = json.loads(path.read_text())
        meta["analog"][0]["unit"] = "kA"
        path.write_text(json.dumps(meta))
        self.assertIn("window.json metadata SHA-256 mismatch",self.reopen().stderr)

    def test_verify_original_inputs(self):
        self.assertEqual(self.reopen("--cfg", self.cfg, "--dat", self.dat).returncode,0)
        for option,path in [("--cfg", self.cfg),("--dat",self.dat)]:
            alt = self.base/path.name
            alt.write_bytes(path.read_bytes()+b"\n")
            r = self.reopen(option,alt)
            self.assertEqual(r.returncode,2)
            self.assertIn(f"{option[2:]} SHA-256 mismatch",r.stderr)

    def test_empty_and_legacy(self):
        run(self.cfg,self.dat,".25",".25","recorded",self.base/"empty")
        self.export = self.base/"empty"
        self.assertIn("0 samples",self.reopen().stdout)
        (self.export/"window.json").write_text('{"format":"trigger-folio/1"}')
        self.assertIn("re-export",self.reopen().stderr)
