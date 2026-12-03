import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import instant, replay
from jsonio import encode, read

FIXTURES = ROOT / 'tests/fixtures'
DEMO = sorted((ROOT / 'examples/releases').glob('*.json'))
OCID = 'ocds-213czf-000-00002'


def release(i, date='2020-01-01T00:00:00Z', **data):
    return dict(ocid='A', id=i, date=date, tag=['tender'], initiationType='tender', **data)


def package(rs):
    return dict(version='1.1', uri='urn:fixture', releases=list(rs))


class RewindTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def save(self, obj, name='a.json'):
        path = Path(self.temp.name) / name
        path.write_text(encode(obj))
        return path

    def run_releases(self, *rs, **kwargs):
        return replay([self.save(package(rs))], 'A', **kwargs)

    def test_upstream(self):
        for expected in sorted(FIXTURES.glob('*-compiled.json')):
            with self.subTest(case=expected.stem):
                path = expected.with_name(expected.name.replace('-compiled', ''))
                data = json.loads(path.read_text())
                actual, _, _ = replay([self.save(package(data))], data[0]['ocid'])
                self.assertEqual(actual, json.loads(expected.read_text()))

    def test_worked_example(self):
        state, events, _ = replay(list(reversed(DEMO)), OCID)
        self.assertEqual(state, json.loads((FIXTURES/'guidance.expected').read_text()))
        self.assertEqual((state,events), replay(DEMO,OCID)[:2])
        prices = [e for e in events if e['path']=='/tender/value/amount']
        self.assertEqual([(e['before'],e['after']) for e in prices], [(None,1000),(1000,2000)])
        self.assertEqual(prices[-1]['source'], str(DEMO[2])+'#/releases/0')
        self.assertEqual(prices[-1]['tag'],['tenderAmendment'])
        at = '2016-02-05T11:30:00+01:00'
        self.assertEqual(replay(DEMO,OCID,instant(at))[0]['tender']['value']['amount'],2000)
        self.assertEqual(replay(DEMO,OCID,instant('2016-02-05T10:29:59.999999999Z'))[0]['tender']['value']['amount'],1000)
        self.assertEqual(len(replay(DEMO,OCID,instant('2016-03-02T00:00:00Z'))[0]['awards']),1)

    def test_duplicates_scoped(self):
        a = release('x')
        b = self.save(package([a,dict(a,ocid='B',tender={'title':'Other'})]),'b.json')
        c = self.save(package([a]),'c.json')
        self.assertIn('identical duplicate',replay([c,b], 'A')[2][0])
        c = self.save(package([dict(a,language='fr')]),'c.json')
        with self.assertRaisesRegex(ValueError,'conflicting release id'):
            replay([b,c], 'A')

    def test_ties(self):
        a = release('x', tender={'value':{'amount':5}})
        b = release('y',date='2020-01-01T01:00:00+01:00', tender={'value':{'amount':7}})
        with self.assertRaisesRegex(ValueError, 'same-instant conflict at /tender/value/amount'):
            self.run_releases(b,a)
        self.assertEqual(self.run_releases(b,a,ties='id')[0]['tender']['value']['amount'],7)
        b['tender']={'title':'supplies'}
        self.assertIn('compatible',self.run_releases(a,b)[2][0])
        a['tender']={'value':None}
        b['tender']={'value':{'amount':12}}
        for r,s in [(a,b),(dict(b,id='x'),dict(a,id='y'))]:
            with self.assertRaisesRegex(ValueError,'same-instant conflict'):
                self.run_releases(r,s)

    def test_subtree_deletion_and_restore(self):
        a = release('a',tender={'id':'A','value':{'amount':1,'currency':'USD'}})
        b = release('b','2020-01-02T00:00:00Z',tender={'value':None})
        c = release('c','2020-01-03T00:00:00Z',tender={'value':{'amount':3}})
        state, events, _ = self.run_releases(c,a,b)
        self.assertEqual(state['tender']['value'],{'amount':3})
        self.assertEqual([(e['operation'],e['before'],e['after']) for e in events if e['path']=='/tender/value/amount'],
                         [('add',None,1),('remove',1,None),('add',None,3)])

    def test_precise_json_and_rfc3339(self):
        a = release('x','2019-12-31T23:59:59.0000000001Z',tender={'value':{'amount':Decimal('999999999999999.123456789')}})
        b = release('y','2020-01-01T00:59:59.0000000002+01:00',tender={'value':{'amount':9}})
        old = self.run_releases(a,b,cutoff=instant(a['date']))[0]
        self.assertIn('999999999999999.123456789',encode(old))
        self.assertEqual(self.run_releases(a,b)[0]['tender']['value']['amount'],9)
        for bad in ['2020-01-01','2020-01-01T00:00:00','2020-01-01T00:00:00+24:00']:
            with self.assertRaises(ValueError):
                instant(bad)

    def test_paths_and_anonymous_append(self):
        a = release('a', tender={'items':[{'id':'a~/b','quantity':2},{'id':1,'quantity':3},{'id':'1','quantity':7}]})
        state, events, _ = self.run_releases(a)
        self.assertEqual(len(state['tender']['items']),3)
        self.assertIn('/tender/items/@s:a~0~1b/quantity',[e['path'] for e in events])
        a = release('a', tender={'amendments':[{'rationale':'A'}]})
        b = release('b','2020-01-02T00:00:00Z', tender={'amendments':[{'rationale':'B'}]})
        self.assertEqual(len(self.run_releases(a,b)[0]['tender']['amendments']),2)

    def test_input_errors(self):
        for data, reason in [(release('a', tender={'extra':1}),'outside'),
                             (release('a', awards=[{'id':'x'},{'id':'x'}]),'duplicate identifier'),
                             (release('a', tender={'items':[{'description':'x'}]}),'missing required identifier'),
                             (release('a', tender={'value':{'amount':'many'}}),'expects')]:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError,reason):
                self.run_releases(data)
        with self.assertRaisesRegex(ValueError,'unsupported declared extensions'):
            replay([self.save(dict(package([]),extensions=['urn:test']))],'A')
        with self.assertRaisesRegex(ValueError,'no eligible releases'):
            self.run_releases(release('a'),cutoff=instant('2010-01-01T00:00:00Z'))
        with self.assertRaisesRegex(ValueError,'duplicate JSON member'):
            read(io.StringIO('{"x": 1, "x": 0}'))
        with self.assertRaisesRegex(ValueError,'invalid JSON number'):
            read(io.StringIO('{"x":NaN}'))

    def test_cli_export(self):
        cmd = [sys.executable,'rewind.py','history',*map(str,DEMO),'--ocid',OCID,'--path','/tender/value/amount']
        out = subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,check=True).stdout
        rows = list(csv.DictReader(io.StringIO(out)))
        self.assertEqual([(r['before'],r['after']) for r in rows],[('null','1000'),('1000','2000')])
        self.assertTrue(rows[-1]['release_id'].endswith('tender-amendment'))
        out = subprocess.run([*cmd,'--format','jsonl'],cwd=ROOT,capture_output=True,text=True,check=True).stdout
        self.assertEqual([json.loads(line)['after'] for line in out.splitlines()],[1000,2000])
        err = subprocess.run([*cmd,'--as-of','bad'],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual((err.returncode,err.stdout),(2,''))
        self.assertIn('offset',err.stderr)
