"""Normal CLI and interval-specific edge cases with independent endpoint values."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from comparison import compare
from test_rewind import package, release

D1, D2, D3, D4 = ('2020-01-0'+str(i) for i in range(1,5))
ZAMBIA = sorted((ROOT/'examples/zambia').glob('*.json'))
OCID = 'ocds-23g63a01-200502'


def at(day):
    return day+'T12:00:00Z'


def item(identity, value):
    return dict(id=identity, value={'amount':value})


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.pkg = Path(temp.name)/'mixed.json'
        rs = [
            release('first',at(D1),awards=[item('A',10),item('B',25)]),
            release('revise',at(D2),awards=[item('A',15)]),
            release('retract',at(D3),awards=None),
            release('restore',at(D4),awards=[item('C',35),item('A',12)]),
        ]
        self.pkg.write_text(json.dumps(package([dict(rs[0],ocid='OTHER',awards=[item('Q',999)])]+rs[::-1])))

    def diff(self,start,end,path=''):
        return compare([self.pkg],'A',start,end,path)

    def test_keyed_add_remove_replace_and_sources(self):
        out = self.diff(D1,D4,'/awards')
        self.assertEqual(out['interval_release_ids'], ['revise','retract','restore'])
        self.assertEqual(out['start']['last_release_id'],'first')
        rows = {r['path']:r for r in out['changes']}
        self.assertEqual(set(rows),{'/awards/@s:A/value/amount','/awards/@s:B','/awards/@s:C'})
        row = rows['/awards/@s:A/value/amount']
        self.assertEqual((row['before'],row['after'],row['baseline_sources'],row['interval_sources']),
                         (10,12,['first'],['revise','retract','restore']))
        for k, op, old, new, evidence in [('B','remove',item('B',25),None,['retract']),
                                          ('C','add',None,item('C',35),['restore'])]:
            row = rows['/awards/@s:'+k]
            self.assertEqual((row['kind'],row['operation'],row['before'],row['after'],row['interval_sources']),
                             ('item',op,old,new,evidence))
        for rid, source in out['sources'].items():
            _, idx = source['source'].split('#/releases/')
            data = json.loads(self.pkg.read_text())['releases'][int(idx)]
            self.assertEqual((data['id'],data['ocid']),(rid,'A'))
        deeper = self.diff(D1,D4,'/awards/@s:C/value/amount')['changes']
        self.assertEqual([(r['path'],r['after']) for r in deeper],[('/awards/@s:C/value/amount',35)])

    def test_empty_intervals_baseline_absent_and_other_process(self):
        equal = self.diff(at(D1), '2020-01-01T13:00:00+01:00')
        self.assertEqual((equal['status'],equal['changes'],equal['interval_release_ids']),('unchanged',[],[]))
        quiet = self.diff(D1,D2,'/awards/@s:B')
        self.assertEqual((quiet['status'],quiet['restored'],quiet['interval_release_ids']),('unchanged',[],['revise']))
        fresh = self.diff('2019-01-01',D1,'/awards')
        self.assertIsNone(fresh['start']['last_release_id'])
        self.assertEqual([r['after']['id'] for r in fresh['changes']],['A','B'])
        mixed = compare([self.pkg],'OTHER','2019-01-01',D4,'/awards')
        self.assertEqual([r['after']['id'] for r in mixed['changes']],['Q'])
        with self.assertRaisesRegex(ValueError,'no eligible releases'):
            compare([self.pkg],'MISSING',D1,D4)

    def test_restoration_and_order(self):
        rs = [release('a',at(D1),awards=[item('A',10),item('B',25)]),
              release('b',at(D2),awards=None),
              release('c',at(D3),awards=[item('B',25),item('A',10)])]
        self.pkg.write_text(json.dumps(package(rs)))
        full = self.diff(D1,D3,'/awards')
        self.assertEqual([(r['kind'],r['before'],r['after']) for r in full['changes']],
                         [('shared_item_order',['@s:A','@s:B'],['@s:B','@s:A'])])
        field = self.diff(D1,D3,'/awards/@s:A/value/amount')
        self.assertEqual((field['status'],field['changes']),('unchanged',[]))
        self.assertEqual(field['restored'],[dict(path='/awards/@s:A/value/amount', value=10, exists=True,
                                                baseline_sources=['a'], interval_sources=['b','c'])])

    def test_cli_official_and_reversed_bounds(self):
        args = [sys.executable,'rewind.py','diff',*ZAMBIA,'--ocid',OCID,'--from','2018-12-31','--to','2019-01-21','--path','/awards']
        proc = subprocess.run(args,cwd=ROOT,capture_output=True,text=True,check=True)
        out = json.loads(proc.stdout)
        root = '/awards/@s:1201'
        rows = {r['path']:r for r in out['changes']}
        self.assertEqual((rows[root+'/value/amount']['before'],rows[root+'/value/amount']['after']), (13363.23,13452))
        self.assertEqual(len(rows),10)
        self.assertEqual(rows[root+'/items/@s:14111500/quantity']['operation'],'remove')
        self.assertNotIn(root+'/items/@s:14111500',rows)
        for ident in ['14111506','14111511']:
            self.assertEqual(rows[root+'/items/@s:'+ident]['kind'],'item')
        bad = subprocess.run(args+['--from','2019-02-01'],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual((bad.returncode,bad.stdout),(2,''))
        self.assertIn('--from must precede',bad.stderr)
