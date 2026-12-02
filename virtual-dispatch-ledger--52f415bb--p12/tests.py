"""Process and evidence checks; run from this directory with python -B tests.py -v."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ledger import ManifestError, audit, compare, read_json


ROOT = Path(__file__).resolve().parent
BEFORE = ROOT / 'examples/before.json'
AFTER = ROOT / 'examples/after.json'


def run(*args):
    return subprocess.run([sys.executable, '-B', *map(str, args)], cwd=ROOT,
                          text=True, capture_output=True, check=False)


def reg(key):
    return dict(kind='register', key=key, impl=key, source='specimen')


def virt(cls, key):
    return {'kind': 'virtual', 'class': cls, 'abc': key, 'source': 'specimen'}


class EvidenceTests(unittest.TestCase):
    def test_independent_subprocess_oracle_cache_invalidation(self):
        observed = run('probe.py')
        self.assertEqual(observed.returncode, 0, observed.stderr)
        self.assertEqual(observed.stdout, (ROOT/'evidence/v0-oracle.csv').read_text())
        for row in csv.DictReader(io.StringIO(observed.stdout)):
            with self.subTest(row=row):
                keys = ['Left', 'Right']
                types = [dict(name=k, abc=True) for k in keys] + [dict(name='Ticket')]
                events = [reg(k) for k in (reversed(keys) if int(row['reverse']) else keys)]
                for key in keys:
                    if int(row[key.lower()]):
                        events.append(virt('Ticket', key))
                if int(row['direct']):
                    events.append(reg('Ticket'))
                answer = audit(dict(types=types, events=events, queries=['Ticket']))
                out = answer['queries']['Ticket']['outcome']
                self.assertEqual(out.get('impl', out['status']), row['outcome'])

    def test_published_pep443_runtime_specimen(self):
        # The public PEP uses the actual collections ABCs. Run separately because
        # ABC.register is global to each ABC object for its lifetime.
        program = """
from collections.abc import Iterable, Container
from functools import singledispatch
class Published: pass
@singledispatch
def f(x): return 'default'
f.register(Iterable, lambda x: 'Iterable')
f.register(Container, lambda x: 'Container')
print(f(Published()))
Iterable.register(Published)
print(f(Published()))
Container.register(Published)
try: f(Published())
except RuntimeError as e: print(str(e))
"""
        result = run('-c', program)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines()[:2], ['default', 'Iterable'])
        self.assertIn('Ambiguous dispatch:', result.stdout.splitlines()[2])
        self.assertIn("collections.abc.Container", result.stdout.splitlines()[2])
        self.assertIn("collections.abc.Iterable", result.stdout.splitlines()[2])

    def test_paths_and_more_specific_virtual_key(self):
        types = [dict(name='Outer', abc=True), dict(name='Inner', abc=True),
                 dict(name='File'),dict(name='Child', bases=['File'])]
        events = [virt('Inner','Outer'), virt('File','Inner'), reg('Inner'),reg('Outer')]
        sample = dict(types=types, events=events, queries=['Child'])
        row = audit(sample)['queries']['Child']
        self.assertEqual(row['outcome']['key'], 'Inner')
        self.assertEqual([e['kind'] for e in row['candidates']['Outer']['via']],
                         ['base', 'virtual', 'virtual'])
        self.assertEqual(row['mro'], ['Child','File','object'])
        sample['events'].append(virt('Child','Outer'))
        self.assertTrue(audit(sample)['virtual'][-1]['already_member'])

    def test_migration_evidence_isolated_and_complete(self):
        before = read_json(BEFORE)
        after = read_json(AFTER)
        result = compare(audit(before), audit(after))
        saved = read_json(ROOT/'evidence/migration.json')
        self.assertEqual(result['changes'], saved['changes'])
        rows = {r['type']:r for r in result['changes']}
        self.assertEqual(rows['Arrival']['change'],'added')
        self.assertEqual(rows['Legacy']['change'],'removed')
        self.assertEqual(rows['Parcel']['after']['keys'],['Indexed','Readable'])
        self.assertEqual(rows['Scan']['after']['key'],'Scan')
        self.assertEqual(rows['Both']['after']['key'],'Readable')
        self.assertEqual([r['source'] for r in result['after']['history']['Readable']],
                         ['loader','new-reader'])
        self.assertEqual(audit(before), result['before'])
        reverse = compare(audit(after), audit(before))
        resolved = next(r for r in reverse['changes'] if r['type']=='Parcel')
        self.assertEqual(resolved['after']['status'],'selected')
        for stage in ('before', 'after'):
            self.assertEqual(result[stage]['queries']['Parcel']['mro'], ['Parcel','object'])

    def test_default_override_and_provenance_changes(self):
        base = dict(types=[{'name':'File'}],events=[reg('object')],queries=['File'])
        newer = dict(base, events=[reg('object'),dict(reg('object'),source='plugin2')])
        row = compare(audit(base),audit(newer))['changes'][0]
        self.assertEqual((row['after']['status'],row['change']),('default','changed'))

    def test_bad_declarations(self):
        for types, events in [
            ([dict(name='A'),dict(name='A')], []),
            ([dict(name='A', bases=['Missing'])], []),
            ([dict(name='A'),dict(name='B',bases=['A','A'])], []),
            ([dict(name='A')], [virt('object','A')]),
            ([dict(name='A',abc=True),dict(name='B',abc=True)],
             [virt('A','B'),virt('B','A')]),
            ([dict(name='A', bases='object')], []),
        ]:
            with self.subTest(types=types,events=events), self.assertRaises(ManifestError):
                audit(dict(types=types, events=events, queries=[]))

    def test_cli_saved_report_reopens_and_error_is_recoverable(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'result.json'
            good = run('ledger.py','diff',BEFORE,AFTER,'-o',path)
            self.assertEqual(good.returncode,0,good.stderr)
            self.assertEqual(run('ledger.py','show',path).stdout,good.stdout)
            trace = run('ledger.py','show',path,'--type','Scan')
            self.assertEqual(trace.returncode,0,trace.stderr)
            self.assertIn('base types[3]',trace.stdout)
            self.assertIn('virtual events[2]',trace.stdout)
            self.assertIn('scan_exact',trace.stdout)
            original = path.read_bytes()
            bad = Path(folder)/'broken.json'
            bad.write_text('{"types":[],"events":[],"queries":["Gone"]}')
            failed = run('ledger.py','diff',BEFORE,bad,'-o',path)
            self.assertEqual(failed.returncode,2)
            self.assertIn('queries[0]',failed.stderr)
            self.assertEqual(path.read_bytes(),original)
            bad.write_text('{"types":[],"types":[]}')
            self.assertIn('duplicate JSON field',run('ledger.py','diff',BEFORE,bad).stderr)
            self.assertEqual(run('ledger.py','diff',BEFORE,AFTER,'-o',BEFORE).returncode,2)
            self.assertEqual(run('ledger.py','show',path,'--type','Missing').returncode,2)
            self.assertEqual(run('ledger.py','diff',BEFORE,AFTER,'-o',path).returncode,0)


if __name__ == '__main__':
    unittest.main()
