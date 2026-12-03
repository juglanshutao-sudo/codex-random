"""Run from the project directory. Only writes under the system temp directory."""
import math
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
sys.dont_write_bytecode=True
from scene import read, analyse
from plates import strip_plan

EXAMPLE=Path('examples/harbour.json')
def call(*args):
    return subprocess.run([sys.executable,'stage.py',*map(str,args)],capture_output=True,text=True)

def fixture(shift=0):
    rows=['########']+['#......#']*6+['########']
    slit=['#'*8]*8
    for y in range(2,6):
        slit[y]='#'*(2+shift)+'.'*4+'#'*(2-shift)
    return dict(format='paper-stage/1',cell_mm=5,eye=dict(x_mm=20,y_mm=20,distance_mm=80),
                layers=[dict(name=str(i),ink='#456456',gap_before_mm=gap,rows=r)
                        for i,(gap,r) in enumerate([(0,rows),(20,slit),(20,['########']*8)])])

class StageTest(unittest.TestCase):
    def test_exact_windows(self):
        for offset in (0,1):
            s=fixture(offset)
            report,_=analyse(s)
            # Back panel bounds [6.67,33.33] in the front plane. Both middle
            # openings project inside them. width = height = 20 * 80/100.
            self.assertAlmostEqual(report['layers'][-1]['visible_front_mm2'],256)
            self.assertAlmostEqual(report['layers'][-1]['visible_sheet_mm2'],576)
            left=12+4*offset
            for c in report['layers'][-1]['visible_cells']:
                x0=20+(left-20)*1.5
                self.assertTrue(c['x']*5<x0+24 and (c['x']+1)*5>x0)

    def test_island_and_occluded(self):
        s=fixture()
        s['layers'][1]['rows'][3]='##.#..##'
        s['layers'][0]['rows']=['########']*8
        r,_=analyse(s)
        self.assertEqual(r['layers'][1]['loose_components'],[[(3,3)]])
        self.assertEqual(r['layers'][1]['visible_front_mm2'],0)
        self.assertEqual(r['layers'][2]['visible_cells'],[])

    def test_independent_rays(self):
        s=read(EXAMPLE)
        report,_=analyse(s)
        w,h=report['width_mm'],report['height_mm']
        out=[0]*(len(s['layers'])+1)
        # Direct rays, independent from edge splitting, projection and tile integration.
        n,m=383,283
        for j in range(m):
            for i in range(n):
                fx=(i+.5)*w/n
                fy=(j+.5)*h/m
                z=0
                for k,l in enumerate(s['layers']):
                    z+=l['gap_before_mm']
                    ex,ey,d=[s['eye'][key] for key in ('x_mm','y_mm','distance_mm')]
                    x=int(math.floor((fx+z*(fx-ex)/d)/s['cell_mm']))
                    y=int(math.floor((fy+z*(fy-ey)/d)/s['cell_mm']))
                    rows=l['rows']
                    if 0<=y<len(rows) and 0<=x<len(rows[0]) and rows[y][x]=='#':
                        out[k]+=1
                        break
                else:
                    out[-1]+=1
        expected=[l['visible_front_mm2'] for l in report['layers']]+[report['escaped_front_mm2']]
        error=[abs(k*w*h/n/m-a)/(w*h) for k,a in zip(out,expected)]
        print('sample grid',n,m,'hits',out,'absolute fraction errors',error)
        self.assertLess(max(error),.004)
        self.assertAlmostEqual(sum(expected),w*h)

    def test_inward_fold_limits(self):
        from folding import span_checks
        small=read('examples/fold-limit.json')
        for gap,status,contact in [(60,'collision',math.sqrt(3375)),(15,'touch_at_flat',0),(9,'clear',None)]:
            small['layers'][1]['gap_before_mm']=gap
            span=span_checks(small)[0]
            self.assertEqual(span['status'],status)
            self.assertEqual(span['from_layer'],1)
            self.assertEqual(span['first_contact_separation_mm'],contact)
            if contact is not None:
                self.assertAlmostEqual(2*math.sqrt((gap/2)**2-(contact/2)**2),15)
        with tempfile.TemporaryDirectory() as root:
            dest=Path(root)/'sample'
            proc=call('render','examples/fold-limit.json',dest)
            self.assertEqual(proc.returncode,0,proc.stderr)
            for body in [proc.stdout,(dest/'summary.md').read_text(),(dest/'assembly.svg').read_text()]:
                self.assertIn('L01-L02 | width 15 mm, span 60 mm | COLLISION at 58.095 mm',body)
            self.assertNotIn('fold span middles inward',(dest/'assembly.svg').read_text())
        self.assertEqual([x['flat_clearance_mm'] for x in span_checks(read(EXAMPLE))],[110,104,112,114])

    def test_operating_fold_study(self):
        import json
        from folding import fold_study
        s=read(EXAMPLE)
        study=fold_study(s)
        half,flat=study['cases']
        for case,clearance,depth in [(half,128-24*math.sin(math.pi/3),36),(flat,104,0)]:
            self.assertAlmostEqual(case['minimum_clearance_mm'],clearance)
            self.assertEqual(case['total_depth_mm'],depth)
            for j,bay in enumerate(case['spans'],1):
                arm=math.hypot(bay['left_tip_x_mm'],bay['tip_depth_mm'])
                self.assertAlmostEqual(arm,s['layers'][j]['gap_before_mm']/2)

        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            for number in (0,.25,1):
                name=root/f'f{number}.json'
                self.assertEqual(call('edit',EXAMPLE,name,'--opening',number).returncode,0)
                dest=root/f'd{number}'
                self.assertEqual(call('render',name,dest).returncode,0)
                case=json.loads((dest/'report.json').read_text())['fold_study']['cases'][0]
                self.assertEqual(case['total_depth_mm'],72*number)
                self.assertEqual(read(dest/'scene.json')['opening_fraction'],number)
            self.assertEqual(call('edit',EXAMPLE,root/'bad','--opening',1.1).returncode,2)
            dest=root/'limit'
            self.assertEqual(call('render','examples/fold-limit.json',dest).returncode,0)
            report=json.loads((dest/'report.json').read_text())
            case=report['fold_study']['cases'][0]
            self.assertTrue(case['contact_limited'])
            self.assertAlmostEqual(case['total_depth_mm'],60*math.cos(math.asin(15/60)))
            self.assertEqual(case['minimum_clearance_mm'],0)
            svg=ET.parse(dest/'fold-study.svg')
            groups=svg.findall('.//{*}g[@data-from-layer="1"]')
            self.assertEqual(len(groups),2)
            for group in groups:
                left,right,ring=group.findall('{*}circle')
                for key in ['cx','cy']:
                    self.assertEqual(left.get(key),right.get(key))
                    self.assertEqual(left.get(key),ring.get(key))

    def test_cli_files(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)
            def ok(*args):
                result=call(*args)
                self.assertEqual(result.returncode,0,result.stderr)
            ok('edit',EXAMPLE,p/'rect','--rect',1,40,12,16,12,'keep')
            ok('edit',p/'rect',p/'eye','--eye',24,60,160)
            ok('edit',p/'eye',p/'gap','--gap',3,26)
            ok('render',p/'gap',p/'export')
            ok('render',p/'export/scene.json',p/'again')
            for child in (p/'export').iterdir():
                self.assertEqual(child.read_bytes(),(p/'again'/child.name).read_bytes())
                if child.suffix=='.svg':
                    doc=ET.parse(child).getroot()
                    self.assertTrue(all(doc.get(k).endswith('mm') for k in ['width','height']))
            crop=ET.parse(p/'export/plate-03.svg').find('.//{*}g[@id="cut"]')
            self.assertEqual(crop.get('data-layer'),'3')
            self.assertIn('M12 31 L140 31',[el.get('d') for el in crop])
            dims=ET.parse(p/'export/bellows-left.svg').find('.//{*}rect')
            self.assertEqual(dims.get('height'),'92')
            self.assertEqual(dims.get('width'),str(int(strip_plan(read(p/'gap'))[0])))
            self.assertEqual(analyse(read(p/'rect'))[0]['front_open_mm2'],7584-16*12)
            self.assertEqual(call('edit',EXAMPLE,p/'bad','--rect',1,1,0,1,2,'hole').returncode,2)
            self.assertFalse((p/'bad').exists())
            self.assertEqual(call('edit',EXAMPLE,p/'bad','--rect',1,0,0,4,4,'hole').returncode,2)
            self.assertEqual(call('render',EXAMPLE,p/'export').returncode,2)

if __name__=='__main__':
    unittest.main(verbosity=2)
