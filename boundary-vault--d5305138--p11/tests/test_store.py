import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from test_v0 import ROOT, invoke


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode()


class StoreContract(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.base = Path(self.temp.name)
        self.source = self.base / 'source'
        self.source.mkdir()
        self.repo = self.base / 'repo'
        self.cli('init', self.repo)

    def tearDown(self):
        self.temp.cleanup()

    def cli(self, *args, code=0, env=None):
        p = invoke(*args, env=env)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return json.loads(p.stdout) if p.stdout else json.loads(p.stderr)

    def snapshot(self, data=b'hello\n'):
        (self.source / 'a.txt').write_bytes(data)
        return self.cli('snapshot', self.repo, self.source)['snapshot']

    def tree(self, sid):
        snap = json.loads((self.repo / 'snapshots' / (sid + '.json')).read_text())
        tree = json.loads((self.repo / 'trees' / (snap['tree'] + '.json')).read_text())
        return snap, tree

    def forge(self, sid, change):
        snapshot, tree = self.tree(sid)
        change(tree)
        raw = encode(tree)
        treeid = hashlib.sha256(raw).hexdigest()
        (self.repo / 'trees' / (treeid + '.json')).write_bytes(raw)
        snapshot['tree'] = treeid
        snapshot['created_ns'] += 1
        raw = encode(snapshot)
        newid = hashlib.sha256(raw).hexdigest()
        (self.repo / 'snapshots' / (newid + '.json')).write_bytes(raw)
        return newid

    def corrupt(self, sid):
        _, tree = self.tree(sid)
        chunk = tree['entries'][0]['chunks'][0]['id']
        file = self.repo / 'objects' / chunk[:2] / chunk
        os.chmod(file, 0o600)
        data = bytearray(file.read_bytes())
        data[-1] ^= 0x80
        file.write_bytes(data)
        return chunk

    def test_corruption_localization_and_restore_nonpublication(self):
        sid = self.snapshot(b'uncorrupted source material' * 2000)
        chunk = self.corrupt(sid)
        report = self.cli('verify', self.repo, sid, code=3)
        self.assertFalse(report['ok'])
        issue = report['issues'][0]
        self.assertEqual((issue['path'], issue['offset'], issue['chunk_index'], issue['object']),
                         ('a.txt', 0, 0, chunk))
        target = self.base / 'restored'
        self.cli('restore', self.repo, sid, '--into', target, code=3)
        self.assertFalse(target.exists())
        self.assertFalse(list(self.base.glob('.bv-restore-*')))
        self.cli('snapshot', self.repo, self.source, code=3)
        self.assertEqual(len(self.cli('list', self.repo)['snapshots']), 1)

    def test_reconstruction_digest_is_independent_of_chunk_digest(self):
        sid = self.snapshot()
        forged = self.forge(sid, lambda tree: tree['entries'][0].update(sha256='0' * 64))
        report = self.cli('verify', self.repo, forged, code=3)
        self.assertEqual(report['issues'][0]['kind'], 'file')
        self.cli('restore', self.repo, forged, '--into', self.base / 'target', code=3)
        self.assertFalse((self.base / 'target').exists())

    def test_manifest_paths_cannot_escape_even_with_valid_hashes(self):
        sid = self.snapshot()
        for path in ('../escape', '/absolute', 'a/b', 'a\\b', 'C:drive', '..', ''):
            with self.subTest(path=path):
                forged = self.forge(sid, lambda tree: tree['entries'][0].update(name=path))
                self.cli('restore', self.repo, forged, '--into', self.base / 'target', code=3)
                self.assertFalse((self.base / 'target').exists())
                self.assertFalse((self.base / 'escape').exists())

    def test_metadata_unicode_empty_and_hardlinks(self):
        (self.source / '空 目录').mkdir()
        (self.source / 'zero').write_bytes(b'')
        file = self.source / 'café.txt'
        file.write_bytes(b'hello UTF-8\n')
        os.chmod(file, 0o640)
        os.utime(file, ns=(1600000000000000000, 1600000000123456789))
        os.link(file, self.source / 'another')
        sid = self.cli('snapshot', self.repo, self.source)['snapshot']
        self.cli('verify', self.repo, '--all')
        target = self.base / 'out'
        self.cli('restore', self.repo, sid, '--into', target)
        self.assertTrue((target / '空 目录').is_dir())
        self.assertEqual((target / 'zero').read_bytes(), b'')
        self.assertEqual((target / 'café.txt').stat().st_mode & 0o777, 0o640)
        self.assertEqual((target / 'café.txt').stat().st_mtime_ns, 1600000000123456789)
        self.assertEqual((target / 'another').read_bytes(), file.read_bytes())
        self.assertNotEqual((target / 'another').stat().st_ino, (target / 'café.txt').stat().st_ino)

    def test_sources_reject_symlinks_fifo_and_repository_nesting(self):
        outside = self.base / 'outside'
        outside.write_bytes(b'never followed')
        link = self.source / 'link'
        link.symlink_to(outside)
        self.cli('snapshot', self.repo, self.source, code=2)
        link.unlink()
        os.mkfifo(self.source / 'pipe')
        self.cli('snapshot', self.repo, self.source, code=2)
        (self.source / 'pipe').unlink()
        self.cli('snapshot', self.repo, self.base, code=2)
        self.assertEqual(self.cli('list', self.repo)['snapshots'], [])

    def test_restore_refuses_existing_target_and_symlink_parent(self):
        sid = self.snapshot()
        target = self.base / 'out'
        target.mkdir()
        (target / 'keep').write_bytes(b'keep')
        self.cli('restore', self.repo, sid, '--into', target, code=2)
        self.assertEqual((target / 'keep').read_bytes(), b'keep')
        parent_link = self.base / 'linked'
        parent_link.symlink_to(target, target_is_directory=True)
        p = invoke('restore', self.repo, sid, '--into', parent_link / 'new')
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse((target / 'new').exists())

    def test_diff_content_metadata_types_added_and_removed(self):
        sid = self.snapshot()
        (self.source / 'a.txt').unlink()
        (self.source / 'a.txt').mkdir()
        (self.source / 'new').write_bytes(b'new')
        new = self.cli('snapshot', self.repo, self.source)['snapshot']
        changes = self.cli('diff', self.repo, sid, new)['changes']
        kinds = {row['path']: row['change'] for row in changes}
        self.assertEqual(kinds['a.txt'], 'type_changed')
        self.assertEqual(kinds['new'], 'added')
        (self.source / 'new').write_bytes(b'changed')
        another = self.cli('snapshot', self.repo, self.source)['snapshot']
        rows = self.cli('diff', self.repo, new, another)['changes']
        self.assertIn('content', next(r for r in rows if r['path'] == 'new')['fields'])

    def test_lock_contention_is_explicit_and_released(self):
        import fcntl
        with (self.repo / '.lock').open('r+b') as locked:
            fcntl.flock(locked, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.cli('list', self.repo, code=5)
        self.cli('list', self.repo)

    def test_empty_directory_still_validates_read_buffer(self):
        self.cli('snapshot', self.repo, self.source, '--read-buffer', '0', code=2)
        self.assertEqual(self.cli('list', self.repo)['snapshots'], [])

    def test_ordinary_source_mutation_aborts(self):
        path = self.source / 'moving.bin'
        path.write_bytes(os.urandom(2 * 1024 * 1024))
        command = [sys.executable, '-m', 'boundary_vault', 'snapshot', str(self.repo),
                   str(self.source), '--read-buffer', '1']
        process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        writes = 0
        while process.poll() is None:
            with path.open('r+b', buffering=0) as file:
                file.write(bytes([writes % 256]))
            writes += 1
            time.sleep(0.005)
        stdout, stderr = process.communicate()
        self.assertGreater(writes, 2)
        self.assertEqual(process.returncode, 6, stdout + stderr)
        self.assertEqual(self.cli('list', self.repo)['snapshots'], [])

    def test_real_process_crash_at_all_publication_boundaries(self):
        old = self.snapshot(b'old bytes' * 2000)
        for index, point in enumerate(('chunk_temp_fsync', 'chunk_published', 'tree_temp_fsync',
                                       'tree_published', 'snapshot_temp_fsync', 'snapshot_published')):
            with self.subTest(point=point):
                (self.source / 'a.txt').write_bytes((point + '\n').encode() * 2000)
                before = {row['snapshot'] for row in self.cli('list', self.repo)['snapshots']}
                env = dict(os.environ, BOUNDARY_VAULT_FAULT=point)
                p = invoke('snapshot', self.repo, self.source, env=env)
                self.assertEqual(p.returncode, 86, p.stdout + p.stderr)
                after = {row['snapshot'] for row in self.cli('list', self.repo)['snapshots']}
                self.assertEqual(len(after - before), int(point == 'snapshot_published'))
                self.cli('verify', self.repo, '--all')
                target = self.base / ('old-' + str(index))
                self.cli('restore', self.repo, old, '--into', target)
                self.assertEqual((target / 'a.txt').read_bytes(), b'old bytes' * 2000)
                for new in after - before:
                    target = self.base / ('new-' + str(index))
                    self.cli('restore', self.repo, new, '--into', target)
                    self.assertEqual((target / 'a.txt').read_bytes(), (self.source / 'a.txt').read_bytes())


if __name__ == '__main__':
    unittest.main()
