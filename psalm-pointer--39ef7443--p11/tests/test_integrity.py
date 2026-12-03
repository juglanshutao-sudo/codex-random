import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from test_pointer import cli, ROOT


class EditionIntegrity(unittest.TestCase):
    def test_actual_choice_stdout(self):
        with TemporaryDirectory() as d:
            result = cli("point","examples/fork.json","--pick","1,2","--out",Path(d)/"song")
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn("selected termination 2/3   #4 still",result.stdout)
            self.assertNotIn("#5 light",result.stdout)
            self.assertNotIn("#3 hold",result.stdout)

    def test_missing_swapped_and_falsely_rehashed(self):
        with TemporaryDirectory() as d:
            folder, other = Path(d)/"song",Path(d)/"other"
            self.assertEqual(cli("point","examples/fork.json","--pick","1,2","--out",folder).returncode,0)
            self.assertEqual(cli("point","examples/fork.json","--pick","1,3","--out",other).returncode,0)
            for name in ("underlay.json","score.gabc","score.svg","practice.wav","manifest.json"):
                path = folder/name
                original = path.read_bytes()
                path.unlink()
                with self.subTest(missing=name):
                    bad = cli("verify",folder)
                    self.assertEqual(bad.returncode,2)
                    self.assertIn(name,bad.stderr)
                path.write_bytes((other/name).read_bytes())
                with self.subTest(swapped=name):
                    self.assertEqual(cli("verify",folder).returncode,2)
                path.write_bytes(original)
            manifest = folder/"manifest.json"
            source = manifest.read_text()
            for name in ("score.gabc","score.svg","practice.wav"):
                path = folder/name
                original = path.read_bytes()
                replacement = (other/name).read_bytes()
                path.write_bytes(replacement)
                hashes = json.loads(source)
                hashes[name] = hashlib.sha256(replacement).hexdigest()
                manifest.write_text(json.dumps(hashes))
                bad = cli("verify",folder)
                self.assertEqual(bad.returncode,2)
                self.assertIn(name,bad.stderr)
                path.write_bytes(original)
                manifest.write_text(source)
            self.assertEqual(cli("verify",folder).returncode,0)

    def test_v1_checks_score_and_sound(self):
        with TemporaryDirectory() as d:
            folder = Path(d)/"old"
            shutil.copytree(ROOT/"demo/dawn",folder)
            # Recreate a V1 ledger if a later demo snapshot was generated.
            (folder/"manifest.json").unlink(missing_ok=True)
            path = folder/"underlay.json"
            ledger = json.loads(path.read_text())
            ledger["format"] = 1
            path.write_text(json.dumps(ledger))
            self.assertEqual(cli("verify",folder).returncode,0)
            (folder/"practice.wav").write_bytes(b"broken old audio")
            self.assertIn("practice.wav",cli("verify",folder).stderr)
