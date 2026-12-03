import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from colorimetry import de00, lab_to_rgb, rgb_to_lab
from ink import read_art
from inkmodel import Model, invert, smooth_indices, validation

class InkTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d=Path(self.tmp.name)
        cfg=json.loads((ROOT/'examples/tr006/condition.json').read_text())
        cfg.update(id='synthetic',press='math fixture',paper='synthetic white',inks=['A','B'],
                   print_order='A then B',source_kind='synthetic',measurement='analytic D50 exercise')
        self.config=self.d/'condition.json'
        self.config.write_text(json.dumps(cfg))
        self.file=self.d/'grid.csv'
        self.rows=[]
        for c in [0,100]:
            for m in [0,100]:
                self.rows.append(['synthetic',f'p{c}_{m}','fit',c,m,95-.30*c-.18*m,40*m/100,-25*c/100])
        self.write(self.rows)
    def write(self,rows):
        with self.file.open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow('condition patch role first_pct second_pct L a b'.split())
            w.writerows(rows)
    def cli(self,*args):
        return subprocess.run([sys.executable,str(ROOT/'ink.py'),*map(str,args)],capture_output=True,text=True)
    def test_delta(self):
        for a,b,x in [([50,2.6772,-79.7751],[50,0,-82.7485],2.0425),
                      ([50,0,0],[50,-1,2],2.3669),([50,2.49,-.001],[50,-2.49,.001],7.1792)]:
            self.assertAlmostEqual(de00(a,b),x,places=4)
            self.assertAlmostEqual(de00(b,a),x,places=4)
    def test_color_roundtrip(self):
        rgb=np.array([[0,0,0],[255,255,255],[4,153,161],[213,28,66]])
        np.testing.assert_array_equal(lab_to_rgb(rgb_to_lab(rgb)),rgb)
    def test_recovery_quantization_and_limit(self):
        md=Model(self.config,self.file)
        for limit in [0,99.9,100,156.7,200]:
            rec,pal=md.palette(17,limit)
            ids,delta=invert(pal,rec,pal,0)
            np.testing.assert_array_equal(rec[ids],rec)
            self.assertEqual(delta.max(),0)
            self.assertLessEqual(rec.sum(axis=1).max()*100/255,limit)
        # Full 0/255 corners are represented on both plates.
        self.assertTrue({(0,0),(255,0),(0,255),(255,255)}<=set(map(tuple,rec)))
    def test_minimum_ink_for_equal_color(self):
        colors=np.tile([75,12,7],(3,1))
        codes=np.array([[0,0],[100,100],[255,255]])
        ids,_=invert(colors[:1],codes,colors,.2)
        self.assertEqual(ids.item(),0)
    def test_continuity_reduces_speckle_without_edge_bleed(self):
        idx=np.zeros((5,5),dtype=int)
        idx[2,2]=1
        idx[:,4]=2
        palette=np.array([[60,0,0],[60,.1,0],[25,10,10]])
        target=palette[idx]
        recipes=np.array([[10,20],[130,170],[230,210]])
        out=smooth_indices(idx,target,np.zeros(idx.shape),recipes,palette,.25)
        self.assertEqual(out[2,2],0)
        self.assertTrue((out[:,4]==2).all())
        self.assertLessEqual(de00(target,palette[out]).max(),.25)
    def test_reject_missing_cell_wrong_condition_and_leak(self):
        for rs in [self.rows[:-1],self.rows+[['x','q','holdout',50,50,60,0,0]],
                   self.rows+[['synthetic','q','holdout',0,0,60,0,0]]]:
            self.write(rs)
            with self.assertRaises(ValueError):
                Model(self.config,self.file)
    def test_repeat_and_holdout(self):
        self.write(self.rows+[['synthetic','h','holdout',50,50,71,20,-12.5],
                              ['synthetic','r','repeat',50,50,72,20,-12.5]])
        val=validation(Model(self.config,self.file))
        self.assertEqual(val['forward_heldout_de00']['median'],0)
        self.assertGreater(val['independent_repeat_de00']['median'],0)
    def test_target_color_and_resolution(self):
        art=self.d/'art.png'
        Image.new('RGB',(7,5),'green').save(art)
        with self.assertRaisesRegex(ValueError,'ICC'):
            read_art(art,False,300)
        with self.assertRaisesRegex(ValueError,'DPI'):
            read_art(art,True,None)
        for value in [0,float('nan')]:
            with self.assertRaisesRegex(ValueError,'DPI'):
                read_art(art,True,value)
        # Orientation 6 rotates the pixel rectangle and swaps the physical axes.
        exif=Image.Exif()
        exif[274]=6
        Image.new('RGB',(7,5),'green').save(art,exif=exif,dpi=(300,200))
        a,dpi,_=read_art(art,True,None)
        self.assertEqual(a.shape,(7,5,3))
        np.testing.assert_allclose(dpi,[200,300],atol=.02)
    def test_chart_centres_and_blank_input_rejection(self):
        out=self.d/'chart'
        ok=self.cli('chart','--condition',self.config,'--out',out,'--levels',3)
        self.assertEqual(ok.returncode,0,ok.stderr)
        with (out/'measure.csv').open() as f:
            records=list(csv.DictReader(f))
        for i,key in enumerate(['first_pct','second_pct'],1):
            with Image.open(out/f'chart-{i}.png') as plate:
                for r in records:
                    gray=plate.getpixel((int(r['center_x_px']),int(r['center_y_px'])))
                    self.assertAlmostEqual((255-gray)*100/255,float(r[key]))
        failed=self.cli('separate','--condition',self.config,'--chart',out/'measure.csv','--art',
                        ROOT/'examples/demo/soundings.png','--out',self.d/'bad')
        self.assertEqual(failed.returncode,2)
        self.assertFalse((self.d/'bad').exists())
        self.assertIn('第 2 行',failed.stderr)
    def test_cli_synthetic_corners(self):
        # Grayscale neutral strips translate cleanly from Lab through sRGB; unique four corners.
        labs=np.array([[90,0,0],[70,18,0],[70,-18,0],[40,0,0]])
        for row,lab in zip(self.rows,labs):
            row[-3:]=lab.tolist()
        self.write(self.rows)
        target=self.d/'art.png'
        Image.fromarray(lab_to_rgb(labs)[None,:,:]).save(target,dpi=(180,180))
        out=self.d/'product'
        args=['separate','--condition',self.config,'--chart',self.file,'--art',target,'--out',out,
              '--assume-srgb','--levels',2,'--limit',200,'--tolerance',0]
        r=self.cli(*args)
        self.assertEqual(r.returncode,0,r.stderr)
        expected=[[255,255,0,0],[255,0,255,0]]
        for i in (1,2):
            with Image.open(out/f'plate-{i}.png') as plane:
                self.assertEqual(np.array(plane).tolist(),[expected[i-1]])
        with Image.open(out/'outside.png') as mask:
            self.assertFalse(np.array(mask).any())
        rerun=self.cli(*args)
        self.assertEqual(rerun.returncode,2)
        self.assertIn('已存在',rerun.stderr)
