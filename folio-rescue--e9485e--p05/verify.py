"""Offline acceptance tests; uses subprocesses to exercise the public CLI."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent


def sha(path, algo='sha512'):
    return hashlib.new(algo, path.read_bytes()).hexdigest()


def snapshot(root):
    return {p.relative_to(root).as_posix(): sha(p) for p in root.rglob('*') if p.is_file()}


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.obj = self.work / 'obj'
        self.bag = self.work / 'bag'
        shutil.copytree(HERE / 'example-object', self.obj)
        self.first = self.obj / 'v001/bits/scan-01'
        self.spare = self.obj / 'v002/bits/duplicate-01'

    def run_cli(self, command, *args, code=0):
        result = subprocess.run([sys.executable, str(HERE/'rescue.py'), command,
                                 str(self.obj), *map(str,args)], capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return json.loads(result.stdout)

    def rewrite(self, fn):
        p = self.obj/'inventory.json'
        inv = json.loads(p.read_bytes())
        fn(inv)
        p.write_text(json.dumps(inv))
        (self.obj/'inventory.json.sha512').write_text(sha(p)+'  inventory.json\n')

    def test_archive_versions_and_bag(self):
        before = snapshot(self.obj)
        self.assertEqual([v['version'] for v in self.run_cli('versions')['versions']], ['v001','v002'])
        self.run_cli('restore', self.bag, '--version', 'v001')
        expected = {'catalogue/记录.txt': b'Water level: 12 cm.\n',
                    'page/original.txt': b'FIELD NOTE 17\nRain gauge, west garden.\n',
                    'unclassified': b''}
        self.assertEqual({p.relative_to(self.bag/'data').as_posix():p.read_bytes()
                          for p in (self.bag/'data').rglob('*') if p.is_file()}, expected)
        self.assertEqual(snapshot(self.obj), before)
        for name in ['manifest-sha256.txt','tagmanifest-sha256.txt']:
            entries = {}
            for line in (self.bag/name).read_text().splitlines():
                h, path = line.split('  ', 1)
                entries[path] = h
                self.assertEqual(h, sha(self.bag/path, 'sha256'))
            if name.startswith('manifest'):
                self.assertEqual(set(entries), {'data/'+p for p in expected})
            else:
                self.assertEqual(set(entries), {'bagit.txt','bag-info.txt','recovery.json','manifest-sha256.txt'})
        self.assertIn(f"Payload-Oxum: {sum(map(len, expected.values()))}.3", (self.bag/'bag-info.txt').read_text())

    def test_redundancy_audit_reports_bad_spare(self):
        self.spare.write_bytes(b"latent damage")
        ordinary = self.run_cli("check")
        self.assertNotIn("replica_audit", ordinary)
        audited = self.run_cli("check", "--all-copies")
        self.assertEqual(audited["file_count"], ordinary["file_count"])
        self.assertEqual(audited["byte_count"], ordinary["byte_count"])
        self.assertEqual(audited["replica_audit"], {"checked": 3, "verified": 2,
                         "failed_sources":["v002/bits/duplicate-01"]})
        self.assertEqual(audited["status"], "recoverable")
        self.first.unlink()
        unusable = self.run_cli("check", "--all-copies", code=1)
        self.assertEqual(unusable["replica_audit"]["verified"], 1)
        self.assertEqual(len(unusable["unrecoverable"]), 2)

    def test_multiblock_sha256_aliases(self):
        content = bytes(range(253)) * 8701
        self.first.write_bytes(content)
        inventory = self.obj / "inventory.json"
        inv = json.loads(inventory.read_bytes())
        checksum = hashlib.sha256(content).hexdigest()
        inv["digestAlgorithm"] = "sha256"
        inv["manifest"] = {checksum: ["v001/bits/scan-01"]}
        inv["versions"] = {"v001": {**inv["versions"]["v001"], "state": {checksum: ["large/α", "large/β"]}}}
        inv["head"] = "v001"
        inventory.write_text(json.dumps(inv))
        (self.obj/"inventory.json.sha512").unlink()
        (self.obj/"inventory.json.sha256").write_text(sha(inventory,"sha256")+"  inventory.json\n")
        self.assertEqual(self.run_cli("check")["byte_count"], 4402706)
        self.run_cli("restore", self.bag)
        self.assertIn("Payload-Oxum: 4402706.2",(self.bag/"bag-info.txt").read_text())
        for entry in ("α","β"):
            self.assertEqual((self.bag/"data/large"/entry).read_bytes(),content)
        self.first.write_bytes(content[:-1])
        broken = self.run_cli("restore",self.work/"second",code=1)
        self.assertEqual(broken["unrecoverable"], ["large/α","large/β"])
        self.assertFalse((self.work/"second").exists())

    def test_bad_first_copy(self):
        self.first.write_bytes(b'wrong')
        report = self.run_cli('check')
        self.assertEqual(report['status'], 'recoverable')
        self.run_cli('restore', self.bag)
        receipt = json.loads((self.bag/'recovery.json').read_bytes())
        row = next(r for r in receipt['content'] if len(r['logical_paths'])==2)
        self.assertEqual(row['source'], 'v002/bits/duplicate-01')
        self.assertEqual(row['attempts'][0]['status'],'digest_mismatch')
        for logical in row['logical_paths']:
            self.assertEqual((self.bag/'data'/logical).read_bytes(), self.spare.read_bytes())

    def test_all_failed_no_bag(self):
        self.first.write_bytes(b'bad')
        self.spare.unlink()
        out = self.run_cli('restore', self.bag, code=1)
        self.assertEqual(out['unrecoverable'], ['images/note 17.txt','readers/note.txt'])
        self.assertEqual(list(self.work.iterdir()), [self.obj])
        self.spare.write_bytes((HERE/'example-object/v001/bits/scan-01').read_bytes())
        self.run_cli('restore', self.bag)

    def test_reject_sidecar_collision_and_existing(self):
        self.bag.mkdir()
        self.run_cli('restore', self.bag, code=2)
        self.assertEqual(list(self.bag.iterdir()), [])
        self.bag.rmdir()
        marker = self.obj/'inventory.json.sha512'
        marker.write_text('0'*128+'  inventory.json\n')
        self.run_cli('restore', self.bag, code=2)
        self.assertFalse(self.bag.exists())

    def test_unsafe_and_shadowed_paths(self):
        for bad in ('../outside','/absolute','readers','images/note 17.txt'):
            with self.subTest(bad=bad):
                self.rewrite(lambda inv: next(iter(inv['versions']['v002']['state'].values())).append(bad))
                self.run_cli('restore', self.bag, code=2)
                self.assertFalse(self.bag.exists())
                shutil.copy(HERE/'example-object/inventory.json', self.obj/'inventory.json')
                shutil.copy(HERE/'example-object/inventory.json.sha512', self.obj/'inventory.json.sha512')

    def test_source_symlink_rejected(self):
        external = self.work/'match'
        self.first.rename(external)
        self.first.symlink_to(external)
        self.spare.unlink()
        self.run_cli('restore', self.bag, code=1)
        self.assertFalse(self.bag.exists())

    def test_reject_destination_inside_object(self):
        self.run_cli('restore', self.obj/'receipt', code=2)
        self.assertFalse((self.obj/'receipt').exists())

    def test_percent_and_linebreak(self):
        def replace(inv):
            names = next(iter(inv['versions']['v002']['state'].values()))
            names[:]=['p%0A/one\r\n二.txt']
        self.rewrite(replace)
        self.run_cli('restore', self.bag)
        self.assertIn('data/p%250A/one%0D%0A二.txt', (self.bag/'manifest-sha256.txt').read_text())
        self.assertTrue((self.bag/'data/p%0A/one\r\n二.txt').is_file())


if __name__ == '__main__':
    unittest.main(verbosity=2)
