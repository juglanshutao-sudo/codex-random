from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'bibportage.py'


class AuditTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / 'moved project'
        self.bundle = self.root / 'received package'
        shutil.copytree(ROOT/'examples/manuscript', self.src)
        # This is an archived V1 export. Its original AUX and TeX installation
        # are deliberately unavailable to the verification and restore commands.
        shutil.copytree(ROOT/'evidence/demo/transfer', self.bundle)

    def call(self, mode, *extra, rc=0, source_args=None):
        if source_args is None:
            source_args = ['--source-root', self.src]
        completed = subprocess.run([sys.executable, '-B', CLI, mode, self.bundle, *extra, *source_args],
                                   cwd=self.root, capture_output=True, text=True)
        self.assertEqual(completed.returncode, rc, completed.stdout+completed.stderr)
        report = json.loads(completed.stdout)
        self.assertEqual(report['ok'], rc == 0)
        return report

    def test_archived_bundle_with_project_moved(self):
        report = self.call('verify')
        self.assertEqual(report['verified_records'], 8)
        self.assertEqual(report['relocated'], [])
        self.assertEqual(report['recomposed_sha256'], sha256((self.bundle/'references.bib').read_bytes()).hexdigest())

    def test_unrelated_edits_shift_offsets(self):
        lib = self.src/'library.bib'
        lib.write_bytes(b'New private notes.\r\n'+lib.read_bytes()+b'\n@misc{outside,title="O"}')
        report = self.call('verify')
        self.assertEqual([r['key'] for r in report['relocated']], ['atlas','north','south','tidal-24'])
        for item in report['relocated']:
            self.assertGreater(item['current_bytes'][0], item['recorded_bytes'][0])

    def test_changed_selected_record_and_damaged_export(self):
        lib = self.src/'library.bib'
        lib.write_text(lib.read_text().replace('Alma Shore', 'Alma Moore'))
        (self.bundle/'references.bib').write_text('edited')
        report = self.call('verify', rc=2)
        self.assertEqual({r['code'] for r in report['issues']}, {'record_changed', 'output_changed'})
        self.assertEqual(next(r['key'] for r in report['issues'] if 'key' in r), 'atlas')
        result = self.root/'restore.bib'
        self.call('restore', result, rc=2)
        self.assertFalse(result.exists())

    def test_recover_missing_output_and_compile(self):
        expected = (self.bundle/'references.bib').read_bytes()
        (self.bundle/'references.bib').unlink()
        report = self.call('verify', rc=2)
        self.assertIn('output_missing', [r['code'] for r in report['issues']])
        out = self.root/'recovered.bib'
        self.call('restore', out)
        self.assertEqual(out.read_bytes(), expected)
        (self.root/'paper.aux').write_text('\\citation{atlas,north,south}\n\\bibstyle{plain}\n\\bibdata{recovered}\n')
        proc = subprocess.run(['bibtex','paper'], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual((self.root/'paper.bbl').read_bytes(), (ROOT/'evidence/demo/full.bbl').read_bytes())
        report = self.call('restore', out, rc=2)
        self.assertEqual(report['issues'][0]['code'], 'destination_exists')
        self.assertEqual(out.read_bytes(), expected)

    def test_removed_parent_record_and_invalid_json(self):
        lib = self.src/'library.bib'
        data = lib.read_bytes()
        lib.write_bytes(data[:data.index(b'@proceedings{tidal-24')])
        report = self.call('verify', rc=2)
        self.assertEqual([(r['code'],r['key']) for r in report['issues']], [('record_missing', 'tidal-24')])
        (self.bundle/'sources.json').write_text('incomplete {')
        report = self.call('restore', self.root/'rebuilt.bib', rc=2)
        self.assertEqual(report['issues'][0]['code'], 'invalid_manifest')
        self.assertFalse((self.root/'rebuilt.bib').exists())

    def test_renamed_sources_and_missing_source(self):
        renamed = [self.src/'new names.bib',self.src/'new collection.bib']
        for before, after in zip(('abbreviations.bib','library.bib'), renamed):
            (self.src/before).rename(after)
        self.call('verify', source_args=['--bib', *renamed])
        report = self.call('verify', source_args=['--bib', *renamed[:1]], rc=2)
        self.assertEqual(report['issues'][0]['code'], 'source_count')
        renamed[1].unlink()
        report = self.call('verify', source_args=['--bib', *renamed], rc=2)
        self.assertIn('source_unavailable', [r['code'] for r in report['issues']])

    def test_invalid_manifest_and_disallowed_source_path(self):
        path = self.bundle/'sources.json'
        manifest = json.loads(path.read_text())
        manifest['records'][0]['bytes'] = [2, -3]
        path.write_text(json.dumps(manifest))
        self.assertEqual(self.call('verify', rc=2)['issues'][0]['code'], 'invalid_manifest')
        del manifest['records'][0]
        manifest['databases'][1] = '../outside.bib'
        for record in manifest['records']:
            if record['source'] == 'library.bib':
                record['source'] = '../outside.bib'
        path.write_text(json.dumps(manifest))
        self.assertIn('source_path', [r['code'] for r in self.call('verify', rc=2)['issues']])

    def test_inconsistent_recomposition_and_ambiguous_match(self):
        path = self.bundle/'sources.json'
        manifest = json.loads(path.read_text())
        manifest['records'].reverse()
        path.write_text(json.dumps(manifest))
        report = self.call('verify', rc=2)
        self.assertEqual(report['issues'][0]['code'], 'recomposition_mismatch')
        manifest['records'].reverse()
        path.write_text(json.dumps(manifest))
        lib = self.src/'library.bib'
        original = lib.read_bytes()
        start, end = manifest['records'][4]['bytes']
        lib.write_bytes(b'Offset change\n'+original+b'\n'+original[start:end])
        report = self.call('verify', rc=2)
        self.assertEqual(report['issues'][0]['code'], 'ambiguous_record')


if __name__ == '__main__':
    unittest.main()
