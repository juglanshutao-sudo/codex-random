"""Regression tests. Optional PDF reads use PyMuPDF (see requirements-test)."""
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geometry import Eye, layout, visible
from plates import origins
from riser import compile_job
import pymupdf

ROOT = Path(__file__).resolve().parents[1]


def unobstructed(faces, idx, eye, height):
    # Independent segment/solid test: cross BOTH ends of every nearer tread
    # along the ray to a chosen point, without using angular bounds.
    target = faces[idx]
    for other in faces[:idx]:
        for y in (other.depth, other.depth + other.run):
            frac=(eye.distance+y)/(eye.distance+target.depth)
            line_height=eye.height+(height-eye.height)*frac
            if line_height < other.top-1e-9:
                return False
    return True


class RiserTest(unittest.TestCase):
    def test_visibility_against_segment_intersections(self):
        rng=random.Random(40152)
        for _ in range(100):
            faces=layout({'width_mm':1000,'steps':[[rng.randint(30,200),rng.randint(50,490)] for _ in range(7)]})
            eye=Eye(rng.uniform(0,1000),rng.uniform(100,3500),rng.uniform(0,1500))
            for i,(f,span) in enumerate(zip(faces,visible(faces,eye))):
                for _ in range(15):
                    v=rng.uniform(0,f.rise)
                    self.assertEqual(v<=span,unobstructed(faces,i,eye,f.top-v))

    def test_a4_coverage(self):
        self.assertEqual(origins(275,275),[0])
        self.assertEqual(origins(276,275),[0,267])
        self.assertEqual(origins(172,172),[0])
        for length in (10,268,275,276,544,2803):
            starts=origins(length,275)
            self.assertLessEqual(starts[-1],length)
            self.assertGreaterEqual(starts[-1]+275,length)
            self.assertTrue(all(a+275-b==8 for a,b in zip(starts,starts[1:])))

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.infile=self.base/'flight.json'
        self.config={'width_mm':420,'steps':[[120,260],[40,260],[195,220]],'eye_mm':[200,650,20],
                     'check_eye_mm':[340,750,600],'frame_mm':[0,230,420,230],'artwork':'sample.svg'}
        self.art=self.base/'sample.svg'
        self.art.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 230"><path fill="#17394d" fill-rule="evenodd" d="M0 0H420V230H0Z M155 100H265V200H155Z"/></svg>')

    def build(self,name='out',roll_only=False):
        self.infile.write_text(json.dumps(self.config))
        return compile_job(self.infile,self.base/name,roll_only)

    def test_vector_fullsize_and_reference_pixels(self):
        result=self.build()
        self.assertEqual(result['risers'][1]['candidate_paths'],0)
        self.assertEqual(result['risers'][1]['visible_height_mm'],0)
        faces=layout(self.config)
        eye=Eye(*self.config['eye_mm'])
        with pymupdf.open(self.base/'out/roll-1to1.pdf') as doc:
            self.assertEqual(len(doc),len(faces))
            for i,(f,page) in enumerate(zip(faces,doc)):
                self.assertAlmostEqual(page.rect.width*25.4/72,f.width,places=3)
                self.assertAlmostEqual(page.rect.height*25.4/72,f.rise,places=3)
                pix=page.get_pixmap(matrix=pymupdf.Matrix(25.4/72,25.4/72),alpha=False)
                for x in range(4,int(f.width)-2,10):
                    for y in range(4,int(f.rise)-2,10):
                        # Convert a 1-mm pixel centre to the artwork independently.
                        t=eye.distance/(eye.distance+f.depth)
                        u=eye.x+(x+.5-eye.x)*t
                        v=230-(eye.height+(f.top-y-.5-eye.height)*t)
                        if min(abs(v-b) for b in (0,100,200,230))<2 or min(abs(u-b) for b in (0,155,265,420))<2:
                            continue
                        # Skip AA at physical silhouettes; test both sides separately.
                        if any(unobstructed(faces,i,eye,f.top-y-d)!=unobstructed(faces,i,eye,f.top-y+1) for d in (0,2)):
                            continue
                        filled=(0<u<420 and 0<v<230 and not(155<u<265 and 100<v<200)
                                and unobstructed(faces,i,eye,f.top-y-.5))
                        expected=(23,57,77) if filled else (255,255,255)
                        self.assertLessEqual(max(abs(a-b) for a,b in zip(pix.pixel(x,y),expected)),2,(i,x,y))
        with pymupdf.open(self.base/'out/a4-tiles.pdf') as doc:
            self.assertEqual(len(doc),len(result['a4_tiles']))
            self.assertAlmostEqual(doc[0].rect.width*25.4/72,297,places=3)
            self.assertAlmostEqual(doc[0].rect.height*25.4/72,210,places=3)
            self.assertIn('50 mm',doc[0].get_text())
            self.assertTrue(any(tile['row']==2 for tile in result['a4_tiles']))
        ET.parse(self.base/'out/proof.svg')

    def test_tile_actual_pixels_vary_with_sheet_offset(self):
        result=self.build()
        scale=pymupdf.Matrix(25.4/72,25.4/72)
        with pymupdf.open(self.base/'out/roll-1to1.pdf') as roll, pymupdf.open(self.base/'out/a4-tiles.pdf') as tiled:
            for spec,page in zip(result['a4_tiles'],tiled):
                physical=roll[spec['riser']-1].get_pixmap(matrix=scale)
                paper=page.get_pixmap(matrix=scale)
                dx,dy=spec['offset_mm']
                w,h=spec['tile_mm']
                for y in range(5,int(h)-2,13):
                    for x in range(5,int(w)-2,17):
                        self.assertEqual(paper.pixel(x+11,y+22),physical.pixel(x+dx,y+dy))

    def test_empty_art_window_export_and_roll_only(self):
        self.config['frame_mm']=[10000,200,420,230]
        result=self.build(roll_only=True)
        self.assertEqual(result['a4_tiles'],[])
        self.assertTrue(all(rec['candidate_paths']==0 for rec in result['risers']))
        self.assertFalse((self.base/'out/a4-tiles.pdf').exists())

    def test_refuse_overwrite_and_bad_input(self):
        self.build()
        existing=(self.base/'out/roll-1to1.pdf').read_bytes()
        with self.assertRaises(ValueError):
            self.build()
        self.assertEqual((self.base/'out/roll-1to1.pdf').read_bytes(),existing)
        for key,value in [('eye_mm',[421,800,1500]),('steps',[[0,200]]),('frame_mm',[1,2,-3,4])]:
            old=self.config[key]
            self.config[key]=value
            with self.assertRaises(ValueError):
                self.build('bad')
            self.config[key]=old
        self.art.write_text('<svg viewBox="0 0 100 100"><path stroke="#000" d="M0 0L1 1"/></svg>')
        with self.assertRaisesRegex(ValueError,'unsupported attribute'):
            self.build('bad')
        self.assertFalse((self.base/'bad').exists())

    def test_nested_viewport_and_flattened_equivalent(self):
        self.config.update({'width_mm':100, 'steps':[[100,100]], 'eye_mm':[50,300,50],
                            'check_eye_mm':[50,300,50], 'frame_mm':[0,100,100,100]})
        outer='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">'
        self.art.write_text(outer+'<svg width="20" height="20" viewBox="0 0 100 100"><rect width="100" height="100" fill="#f00"/></svg></svg>')
        with self.assertRaisesRegex(ValueError,'nested <svg> viewport'):
            self.build()
        self.assertFalse((self.base/'out').exists())
        self.art.write_text(outer+'<g><rect width="20" height="20" fill="#f00"/></g></svg>')
        self.build()
        for name,dx,dy in [('roll-1to1.pdf',0,0),('a4-tiles.pdf',11,22)]:
            with pymupdf.open(self.base/'out'/name) as doc:
                pix=doc[0].get_pixmap(matrix=pymupdf.Matrix(25.4/72,25.4/72))
                self.assertEqual(pix.pixel(dx+10,dy+10),(255,0,0))
                self.assertEqual(pix.pixel(dx+60,dy+60),(255,255,255))

    def test_station_deviation_visibility_and_plates(self):
        self.config.update({'eye_mm':[200,650,600],'check_eye_mm':[200,650,0],
                            'frame_mm':[0,620,420,680],
                            'view_scan':{'tolerance_mm':6,'step_mm':10,'half_steps':[3,4,3]}})
        self.art.write_text('<svg viewBox="0 0 420 680"><rect width="420" height="680" fill="#222"/></svg>')
        self.build('a')
        scan=json.loads((self.base/'a/view-scan.json').read_text())
        samples={s['offset_mm']:s for s in scan['single_axis']['x']['samples']}
        self.assertEqual(samples[0]['max_mm'],0)
        self.assertEqual(samples[0]['status'],'pass')
        # Shift of a fixed point under a lateral change depends only on its
        # depth. R03 is at 520 mm, hence 520/(520+650) mm per mm eye shift.
        self.assertAlmostEqual(samples[10]['max_mm'],5200/1170,places=4)
        self.assertEqual(samples[10]['status'],'pass')
        self.assertEqual(samples[30]['status'],'fail')
        self.assertGreater(scan['witness']['hidden'],0)
        self.assertEqual(scan['witness']['status'],'fail')
        self.config['check_eye_mm']=[250,800,500]
        self.build('b')
        for out in ('roll-1to1.pdf','a4-tiles.pdf','risers/R01.svg','risers/R02.svg','risers/R03.svg','view-grid.csv'):
            self.assertEqual((self.base/'a'/out).read_bytes(),(self.base/'b'/out).read_bytes(),out)
        self.assertNotEqual((self.base/'a/standing-guide.pdf').read_bytes(),(self.base/'b/standing-guide.pdf').read_bytes())

    def test_no_ink_station_is_insufficient(self):
        self.config['frame_mm']=[2000,120,420,230]
        self.build()
        scan=json.loads((self.base/'out/view-scan.json').read_text())
        self.assertEqual(scan['anchors'],[])
        self.assertEqual(scan['witness']['status'],'insufficient')
        self.assertIsNone(scan['single_axis']['x']['connected_passing_sample_offsets_mm'])
        self.assertEqual(scan['floor_passing'],0)

    def test_curve_and_relative_commands(self):
        self.art.write_text('<svg viewBox="-4 -3 10 8"><g fill="#abc"><path d="M-2 -1 q2 -2 4 0 a2 2 0 0 1 -2 2z"/></g></svg>')
        result=self.build()
        self.assertTrue(any(r['candidate_paths'] for r in result['risers']))
        s=''.join(p.read_text() for p in (self.base/'out/risers').glob('*.svg'))
        self.assertIn('C',s)
        self.assertIn('#aabbcc',s)


if __name__=='__main__':
    unittest.main()
