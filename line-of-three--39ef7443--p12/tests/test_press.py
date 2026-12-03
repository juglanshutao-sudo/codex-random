import copy
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from model import Edition, Layout, SpecError
from press import compile_edition, segment_report
from reread import Plate, N

ROOT=Path(__file__).resolve().parents[1]
BASE=json.loads((ROOT/'examples/trim.json').read_text())


class PressTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def build(self,d):
        spec=self.root/'spec.json'
        spec.write_text(json.dumps(d))
        compile_edition(spec,self.root/'out')
        self.path=self.root/'out/plate.svg'
        return Plate(self.path)

    def test_zero_error_endpoints_and_touch(self):
        d=copy.deepcopy(BASE)
        d['contact_mm']=[0,0]
        plate=self.build(d)
        for a,b in ((5,1),(20,8),(14,2.3)):
            r=plate.read(a,b)
            self.assertEqual(r["status"],"inside")
            self.assertAlmostEqual(r["read"],a+b+2,places=8)
            self.assertEqual(r["on_scale_interval"][0],r["on_scale_interval"][1])

    def test_domain_validation(self):
        for kind,lo,hi in [('log',-1,2),('log',0,2),('reciprocal',-2,0),('reciprocal',-2,2),
                           ('affine',3,3),('affine',4,2),('affine',True,3)]:
            d=copy.deepcopy(BASE)
            d['axes']['A'].update(kind=kind,domain=[lo,hi])
            with self.subTest(kind=kind,domain=(lo,hi)), self.assertRaises(SpecError):
                Edition.load(d)

    def test_bounds_bad_settings(self):
        for key,value in [('paper_mm',[120,200]),('contact_mm',[.2,-.1]),('target_abs',float('nan')),
                          ('min_tick_mm',False),('checks',[[20,9]]),('what',1)]:
            with self.subTest(key=key),self.assertRaises(SpecError):
                Edition.load({**BASE,key:value})

    def test_general_mixed_transforms_and_negative_branch(self):
        # -2 ln(a)+1/b+4 - .5c = 0, where B stays on its negative branch.
        import math
        d=copy.deepcopy(BASE)
        d['axes']['A'].update(kind='log',gain=-2,domain=[1,3])
        d['axes']['B'].update(kind='reciprocal',gain=1,offset=4,domain=[-4,-1])
        d['axes']['C'].update(kind='affine',gain=-.5,domain=[1,8])
        d['checks']=[[1,-4],[3,-1]]
        plate=self.build(d)
        for a in (1,1.2,2,3):
            for b in (-4,-1.5,-1):
                self.assertAlmostEqual(plate.read(a,b)['read'],2*(-2*math.log(a)+1/b+4),places=7)

    def test_minimum_spacing_and_minor_decoding(self):
        for spec in (ROOT/'examples').glob('*.json'):
            d=json.loads(spec.read_text())
            self.build(d)
            xml=ET.parse(self.path)
            for role in 'ABC':
                nodes=xml.findall(f".//{N}g[@id='ruler-{role}']/{N}line[@data-value]")
                rows=sorted((float(n.get('y1')),float(n.get('data-value')),n.get('data-labeled')=='1') for n in nodes)
                self.assertGreaterEqual(min(b[0]-a[0] for a,b in zip(rows,rows[1:])),d['min_tick_mm']-1e-7)
                idx=[i for i,r in enumerate(rows) if r[2]]
                self.assertEqual((idx[0],idx[-1]),(0,len(rows)-1))
                for i,j in zip(idx,idx[1:]):
                    for k in range(i+1,j):
                        val=rows[i][1]+(rows[j][1]-rows[i][1])*(k-i)/(j-i)
                        self.assertAlmostEqual(val,rows[k][1])

    def test_reopening_shifted_coordinates_changes_reading(self):
        self.build(BASE)
        tree=ET.parse(self.path)
        lines=tree.findall(f".//{N}g[@id='ruler-C']/{N}line")
        for ln in lines:
            for attr in ('y1','y2'):
                ln.set(attr,str(float(ln.get(attr))+.75))
        tree.write(self.path)
        self.assertGreater(abs(Plate(self.path).read(10,4)['read']-16),.05)

    def test_segment_envelope_and_candidate_selection(self):
        for spec in (ROOT/'examples').glob('*.json'):
            d=json.loads(spec.read_text())
            plate=self.build(d)
            layout=Layout(Edition.load(d))
            delta=(1-layout.t)*plate.err[0]+layout.t*plate.err[1]
            self.assertAlmostEqual(delta/layout.k,min(p[2] for p in layout.candidates))
            ruler=plate.rulers['C']
            segments=list(segment_report(ruler,delta,1))
            for i,seg in enumerate(segments):
                for j in range(11):
                    y=ruler.ys[i]+(ruler.ys[i+1]-ruler.ys[i])*j/10
                    for signed in (-delta,delta):
                        q=max(ruler.ys[0],min(ruler.ys[-1],y+signed))
                        self.assertLessEqual(abs(ruler.value(q)-ruler.value(y)),seg[3]+1e-6)

    def test_partial_outside_and_unreachable(self):
        d=copy.deepcopy(BASE)
        d['axes']['C']['domain']=[12,21]
        plate=self.build(d)
        self.assertIsNone(plate.read(5,1)['on_scale_interval'])
        self.assertEqual(plate.read(9,1)['status'],'edge')
        r=plate.read(8.999,1)
        self.assertIsNone(r['read'])
        self.assertIsNotNone(r['on_scale_interval'])
        with self.assertRaises(ValueError):
            plate.read(21,1)

    def test_hidden_numeric_tags_do_not_calibrate_the_reader(self):
        self.build(BASE)
        tree=ET.parse(self.path)
        for node in tree.findall(f".//{N}line[@data-value]"):
            node.set("data-value","999")
        tree.write(self.path)
        self.assertAlmostEqual(Plate(self.path).read(10,4)["read"],16,places=7)

    def test_visible_questions_answers_and_outward_intervals_at_offset(self):
        from decimal import Decimal
        plate=self.build(json.loads((ROOT/'docs/reviews/arts-offset-v1.json').read_text()))
        dest=self.path.parent
        card=[n.text for n in ET.parse(dest/'practice.svg').iter(N+'text')]
        for expected in ('1000000.1','1000000.4','01   1000000.35','02   1000000.65'):
            self.assertIn(expected,card)
        proof=(dest/'proof.md').read_text()
        for a in (1000000.1,1000000.4):
            line=next(s for s in proof.splitlines() if s.startswith(f"| {a} |"))
            _,_,_,answer,interval,_,_=line.split('|')
            self.assertEqual(float(answer),a+.25)
            lo,hi=map(Decimal,interval.strip().split('–'))
            row=plate.read(a,.25)
            self.assertLessEqual(lo,Decimal(str(row['on_scale_interval'][0])))
            self.assertGreaterEqual(hi,Decimal(str(row['on_scale_interval'][1])))

    def test_visible_geometry(self):
        self.build(BASE)
        for node,key,val in [('group','display','none'),('parent','visibility','hidden'),
                             ('group','style','display:none'),('line','stroke-width','0'),
                             ('text','fill','none'),('text','opacity','0')]:
            with self.subTest(node=node,key=key):
                tree=ET.parse(self.path)
                group=tree.find(f".//{N}g[@id='ruler-C']")
                if node=='parent':
                    parent=ET.SubElement(tree.getroot(),N+'g')
                    tree.getroot().remove(group)
                    parent.append(group)
                    element=parent
                else:
                    element=group if node=='group' else group.find(N+node)
                element.set(key,val)
                bad=self.root/'invalid.svg'
                tree.write(bad)
                with self.assertRaises(ValueError):
                    Plate(bad)

    def test_invalid_plate(self):
        for bad in ['<svg/>','not xml']:
            p=self.root/'bad.svg'
            p.write_text(bad)
            with self.assertRaises(ValueError):
                Plate(p)


if __name__=='__main__':
    unittest.main()
