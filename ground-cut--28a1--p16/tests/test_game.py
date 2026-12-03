import copy
import json
import os
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cut import analyze
from experiments import graph
from game import Board, Solver, simplest
from verify import verify

def cert(spec,first='B',play=()):
    result,solver=analyze(spec,first,list(play),32768)
    return dict(format='ground-cut/1',graph=spec,first=first,play=list(play),report=result,
                states=[solver.describe(m) for m in sorted(solver.values)])

def sample(name):
    return json.loads((ROOT/'examples'/f'{name}.json').read_text())

def value(spec):
    b=Board(spec)
    return Solver(b).value(b.initial)

class RedBlueTests(unittest.TestCase):
    def test_six_iit_examples(self):
        values=[(graph([(0,1)],'B'),'1'),(graph([(0,1)],'R'),'-1'),
                (sample('BR'),'1/2'),(sample('fork'),'-1/4'),(sample('BRB'),'3/4'),
                (sample('crowned'),'-1/2')]
        for g,v in values:
            with self.subTest(v=v):
                c=cert(g)
                self.assertEqual(c['report']['initial_value'],v)
                self.assertEqual(verify(c),c['report']['visited'])

    def test_four_stalk_external_case(self):
        c=cert(sample('berlekamp-four'))
        p=c['report']['position']
        self.assertEqual(verify(c),360)
        self.assertEqual(p['bounds'],{'B':'-1/8','R':'1/8'})
        self.assertEqual(p['value'],'0')

    def test_two_blue_moves_opposite_winners(self):
        for cut,expected in [('blue-foot','R'),('crossbar','B')]:
            c=cert(sample('choice'),play=[cut])
            self.assertEqual(c['report']['turn'],'R')
            self.assertEqual(c['report']['position']['winner']['R_first'],expected)
            self.assertGreater(verify(c),1)

    def test_empty_and_activity(self):
        c=cert(sample('empty'))
        self.assertEqual(verify(c),1)
        self.assertEqual(c['report']['position']['winner'],dict(B_first='R',R_first='B'))
        c=cert(sample('loose'),'R',['foot'])
        self.assertEqual(c['report']['initially_fallen'],['drift'])
        self.assertEqual(c['report']['history'][0]['fallen'],['loop'])
        self.assertGreater(verify(c),1)

    def test_second_path(self):
        for name,expected in [('BR',['tip']),('brace',[]),('parallel',[])]:
            self.assertEqual(cert(sample(name),play=['foot'])['report']['history'][0]['fallen'],expected)
        p=cert(sample('brace'))['report']['position']
        self.assertEqual(p['bounds'],{'B':'1/2','R':'2'})
        self.assertEqual(p['value'],'1')

    def test_sum_and_negation(self):
        examples=list(map(sample,['BR','RB','BRR','fork','crowned','brace','parallel','loose','empty']))
        for g in examples:
            neg=copy.deepcopy(g)
            for r in neg['edges']:
                r['color']='B' if r['color']=='R' else 'R'
            self.assertEqual(value(neg),-value(g))
            for h in examples:
                parts=[(prefix,data) for prefix,data in [('L_',g),('R_',h)]]
                joined=dict(ground=[prefix+n for prefix,data in parts for n in data['ground']],edges=[])
                for prefix,data in parts:
                    joined['edges'].extend(dict(id=prefix+r['id'],u=prefix+r['u'],v=prefix+r['v'],color=r['color'])
                                           for r in data['edges'])
                self.assertEqual(value(joined),value(g)+value(h))
        self.assertEqual(value(sample('sum')),0)

    def test_one_sided_and_wide_simplicity(self):
        cases=[(None,None,0),(None,4,0),(-4,None,0),(1,None,2),(None,-2,-3),
               (Fraction(3,4),None,1),(0,4,1),(-4,0,-1),(-1,1,0),(0,Fraction(1,8),Fraction(1,16))]
        for lo,hi,v in cases:
            self.assertEqual(simplest(lo,hi),v)

    def test_parallel_ground_loop_and_turn(self):
        g=graph([(0,0),(0,1),(0,1)],'BRB')
        c=cert(g,'R',['1','2'])
        self.assertEqual(c['report']['position']['value'],'1')
        self.assertGreater(verify(c),1)
        with self.assertRaisesRegex(ValueError,'轮到'):
            cert(sample('BR'),'R',['foot'])
        with self.assertRaisesRegex(ValueError,'当前接地'):
            cert(sample('BR'),'B',['foot','tip'])

    def test_budget_and_errors(self):
        g=graph([(0,1),(0,2),(0,3)],'BRB')
        with self.assertRaisesRegex(ValueError,'状态限额'):
            analyze(g,'B',[],7)
        self.assertEqual(analyze(g,'B',[],8)[0]['visited'],8)
        for err in [dict(ground=[],edges=[]),dict(ground=['g'],edges=[{}]),
                    dict(ground=['0'],edges=g['edges']*2),graph([(0,1)],'X'),
                    graph([(0,i+1) for i in range(19)],'B'*19)]:
            with self.assertRaises(ValueError):
                Board(err)

    def test_certificate_mutations(self):
        source=cert(sample('crowned'),play=['west','foot'])
        cases=[lambda c:c['states'].pop(0),
               lambda c:c['states'][-1].update(value='-1/4'),
               lambda c:c['states'][-1]['moves'][0].update(optimal=not c['states'][-1]['moves'][0]['optimal']),
               lambda c:c['states'][-1]['moves'][0].update(fallen=['ghost']),
               lambda c:c['report']['history'].reverse(),
               lambda c:c.update(first='R')]
        for change in cases:
            c=copy.deepcopy(source)
            change(c)
            with self.assertRaises(ValueError):
                verify(c)

    def test_certificate_input_aliases(self):
        with tempfile.TemporaryDirectory() as d:
            original=Path(d)/'board.json'
            raw=(ROOT/'examples/BR.json').read_bytes()
            original.write_bytes(raw)
            symlink=Path(d)/'symbolic.json'
            symlink.symlink_to(original)
            hardlink=Path(d)/'hard.json'
            os.link(original,hardlink)
            for target in (original,symlink,hardlink):
                with self.subTest(target=target.name):
                    original.write_bytes(raw)
                    p=subprocess.run([sys.executable,'-B',str(ROOT/'cut.py'),str(original),
                                      '--certificate',str(target)],capture_output=True,text=True)
                    self.assertEqual(p.returncode,2)
                    self.assertEqual(original.read_bytes(),raw)
                    self.assertEqual(target.read_bytes(),raw)

    def test_certificate_mask_types(self):
        for index,wrong in [(0,False),(1,True),(0,0.0),(1,'1')]:
            with self.subTest(index=index, value=wrong):
                c=cert(sample('BR'))
                c['states'][index]['mask']=wrong
                with self.assertRaisesRegex(ValueError,'掩码'):
                    verify(c)

    def test_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'certificate.json'
            cmd=[sys.executable,'-B',str(ROOT/'cut.py'),str(ROOT/'examples/BRR.json')]
            p=subprocess.run(cmd+['--first','R','--play','leaf','--json','--certificate',str(path)],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual(json.loads(p.stdout)['position']['value'],'1/2')
            subprocess.run([sys.executable,'-B',str(ROOT/'verify.py'),str(path)],capture_output=True,check=True)
            p=subprocess.run(cmd+['--play','tip'],capture_output=True,text=True)
            self.assertEqual(p.returncode,2)
            self.assertFalse(p.stdout)

if __name__=='__main__':
    unittest.main()
