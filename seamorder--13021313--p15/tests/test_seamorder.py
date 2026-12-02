import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from geometry import block, identity
from planner import solve
from replay import verify


def sample(name):
    return json.loads((ROOT / 'examples' / (name+'.json')).read_text())


def cli(*args):
    return subprocess.run([sys.executable,'-B',str(ROOT/'seamorder.py'),*args],text=True,capture_output=True)


class BlockTests(unittest.TestCase):
    def test_models(self):
        for name,kind in [('tee','slicing'),('signal-flags','slicing'),('pinwheel','blocked'),('framed-pinwheel','blocked')]:
            with self.subTest(name=name):
                o,p=block(sample(name))
                cert=solve(o,p)
                self.assertEqual(cert['kind'],kind)
                self.assertIn('verified',verify(o,p,cert))
                if name=='framed-pinwheel':
                    self.assertNotIn('Border',cert['region'])
                if name=='signal-flags':
                    self.assertIn('4 joins',verify(o,p,cert))

    def test_equivalent_rings(self):
        base=sample('tee')
        o,p=block(base)
        base['boundary']=[[0,0],[0,8],[8,8],[8,0],[4,0],[0,0]]
        self.assertEqual(identity(o,p),identity(*block(base)))
        single={'boundary':[[0,0],[-9,2],[-1,5]],'pieces':{'A':[[0,0],[-9,2],[-1,5]]}}
        o,p=block(single)
        self.assertIn('0 joins',verify(o,p,solve(o,p)))

    def test_bad_geometry(self):
        base=sample('tee')
        variants=[
            ('gap', {'Plum':[[0,0],[2,0],[2,8],[0,8]]}),
            ('overlaps', {'Plum':[[0,0],[4,0],[4,8],[0,8]]}),
            ('outside', {'Plum':[[-1,0],[3,0],[3,8],[0,8]]}),
            ('convex', {'Plum':[[0,0],[3,0],[1,3],[3,8],[0,8]]}),
            ('zero area', {'Plum':[[0,0],[3,8],[0,8],[3,0]]}),
            ('repeated', {'Plum':[[0,0],[3,0],[3,8],[3,0],[0,8]]}),
            ('integers', {'Plum':[[False,0],[3,0],[3,8],[0,8]]})]
        for error, replacement in variants:
            raw=copy.deepcopy(base)
            raw['pieces'].update(replacement)
            with self.subTest(error=error), self.assertRaisesRegex(ValueError,error):
                block(raw)

    def test_damaged_plans(self):
        o,p=block(sample('tee'))
        orig=solve(o,p)
        bad=[]
        for key,val in [('step',True),('seam',[[3,1],[3,6]]),('step',1),('children',[])]:
            c=copy.deepcopy(orig);c['tree'][key]=val;bad.append(c)
        c=copy.deepcopy(orig);c['tree']['children'][1]=c['tree']['children'][0];bad.append(c)
        for cert in bad:
            with self.assertRaises(ValueError):
                verify(o,p,cert)
        o,p=block(sample('pinwheel'));orig=solve(o,p)
        c=copy.deepcopy(orig);c['barriers'].pop()
        with self.assertRaises(ValueError): verify(o,p,c)
        c=copy.deepcopy(orig);next(r for r in c['barriers'] if 'crosses' in r)['crosses']='Heart'
        with self.assertRaises(ValueError): verify(o,p,c)

    def test_cli(self):
        source=ROOT/'examples'/'signal-flags.json'
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'plan.json'; svg=Path(tmp)/'index.svg'
            cmd=cli('plan',source,'--sheet',svg)
            self.assertEqual(cmd.returncode,0,cmd.stderr)
            ElementTree.parse(svg)
            f.write_text(cmd.stdout)
            self.assertEqual(cli('replay',source,f).returncode,0)
            self.assertEqual(cli('replay',ROOT/'examples/tee.json',f).returncode,2)
            f.write_text('{"pieces":{},"pieces":{}}')
            self.assertIn('duplicate',cli('plan',f).stderr)
            self.assertEqual(cli('plan',source,'--sheet',source).returncode,2)

    def test_print_packet_and_minimum_depth(self):
        from sheet import pages
        from planner import minimum_depth,tree_depth
        outline=[[0,0],[16,0],[16,16],[0,16]]
        strips={f'Patch_{i}':[[i,0],[i+1,0],[i+1,16],[i,16]] for i in range(16)}
        o,p=block({'boundary':outline,'pieces':strips})
        first=solve(o,p)
        best=minimum_depth(o,p)
        self.assertEqual((tree_depth(first['tree']),tree_depth(best['tree'])),(15,4))
        self.assertIn('depth 4',verify(o,p,best))
        diagrams=pages(o,p,best)
        join_labels=[]; locations=0
        for diagram in diagrams:
            doc=ElementTree.fromstring(diagram)
            self.assertEqual((doc.get('width'),doc.get('height')),('210mm','297mm'))
            texts=[e.text for e in doc.iter('{http://www.w3.org/2000/svg}text')]
            join_labels.extend(t for t in texts if t.startswith('JOIN '))
            locations+=texts.count('PATCH')
        self.assertEqual(join_labels,[f'JOIN {i}' for i in range(1,16)])
        self.assertEqual(locations,16)
        self.assertGreater(len(diagrams),1)
        self.assertEqual(minimum_depth(*block(sample('pinwheel')))['kind'],'blocked')
