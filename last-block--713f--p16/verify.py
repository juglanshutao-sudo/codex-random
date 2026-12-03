"""Reprint the exported SVG cuts via an independent scanline reader and colour model."""
import json, re, tempfile, unittest, warnings, subprocess, sys
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from PIL import Image

OUT=Path('output')

def read_cuts(folder,w,h,stages):
    live=np.ones((h,w),dtype=bool)
    for stage in range(1,stages+1):
        root=ET.parse(folder/f'cut-{stage:02}.svg').getroot()
        elem=next(e for e in root.iter() if e.get('id')=='new-cut')
        cut=np.zeros((h,w),dtype=bool)
        source=elem.get('d');consumed=0
        for item in re.finditer(r'M(\d+) (\d+)h(\d+)v(\d+)h-(\d+)Z',source):
            assert item.start()==consumed
            consumed=item.end()
            x,y,r,b,r2=map(int,item.groups())
            assert r==r2 and r>0 and b>0 and x+r<=w and y+b<=h
            area=cut[y:y+b,w-x-r:w-x]
            assert not area.any()
            area[:]=True
        assert consumed==len(source)
        assert not np.any(cut&~live)
        live&=~cut
        yield cut,live.copy()

def translate(matrix,x,y):
    rolled=np.roll(matrix,(y,x),(0,1))
    if x>0: rolled[:,:x]=0
    elif x<0: rolled[:,x:]=0
    if y>0: rolled[:y]=0
    elif y<0: rolled[y:]=0
    return rolled

def replay():
    data=json.loads((OUT/'run.json').read_text())
    w,h=data['grid']; rng=np.random.default_rng(data['grain_seed'])
    sheet=np.clip(rng.normal(0,1.15,(h,w,1))+data['paper'],0,255)
    texture=rng.normal(0,.026,(h,w))
    pores=rng.random((h,w))<.006
    for step in range(1,5): texture-=translate(pores,step,0)*.052
    sum_relief=np.zeros((h,w),dtype='uint8')
    history=np.zeros_like(sum_relief)
    errors=[]
    for rec,ink,(delta,mask) in zip(data['states'],data['inks'],read_cuts(OUT,w,h,4)):
        assert mask.sum()==rec['remaining'] and delta.sum()==rec['new_cut']
        sum_relief+=mask
        x,y=rec['offset']
        history|=translate(mask.astype('uint8'),x,y)<<(rec['stage']-1)
        fine=texture+rng.normal(0,.019,(h,w))+rng.normal(0,.013,(h,1))
        cover=translate(mask*np.clip(.92+fine,0,1),x,y)[:,:,None]*ink['opacity']
        sheet=sheet*(1-cover)+np.array(ink['rgb'])*(.68+.32*sheet/255)*cover
        reference=np.rint(sheet).astype('int16')
        jpg=np.array(Image.open(OUT/f"proof-{rec['stage']:02}.jpg")).astype('int16')
        mae=float(np.abs(jpg-reference).mean())
        assert mae<2.7,(mae,rec['stage'])
        errors.append(round(mae,4))
    original=np.array(Image.open(OUT/'depth.png'))
    assert np.array_equal(original,sum_relief)
    spot=data['witness'];x,y=spot['paper']
    violations=int((~np.isin(history,[0,1,3,7,15])).sum())
    assert history[y,x]==11 and sum_relief[y,x]==4
    assert violations==spot['nonprefix_registered'] and spot['nonprefix_aligned']==0
    return dict(pale_to_dark_jpeg_channel_mae=errors,grid_cells=w*h,
                repeated_cut_cells=0,depth_reconstruction_errors=0,nonprefix_sheet_cells=violations,
                witness=[x,y,int(history[y,x])],svg_reads=4)

class PressChecks(unittest.TestCase):
    def test_stage_oracle(self):
        from probe import run
        self.assertGreater(run()['incompatible_single_coats']['reduction_sse'],0)
    def test_flat_and_saturated(self):
        from press import reductions
        for v in [0,4]:
            seen=list(reductions(np.full((2,3),v),4))
            self.assertEqual([int(m.sum()) for _,m in seen],[6 if v else 0]*4)
    def test_offsets_do_not_wrap(self):
        from press import shift
        q=np.arange(24).reshape(4,6)
        for dx in [-11,-6,-2,0,1,5,6,9]:
            for dy in [-8,-2,0,1,4,10]:
                self.assertTrue(np.array_equal(shift(q,dx,dy),translate(q,dx,dy)))
    def test_irreversible_random(self):
        from press import reductions
        rng=np.random.default_rng(5713)
        for _ in range(80):
            n=int(rng.integers(2,6)); d=rng.integers(0,n+1,(13,28),dtype='uint8')
            prior=np.ones_like(d,dtype=bool)
            for s,(cut,mask) in enumerate(reductions(d,n),1):
                self.assertFalse(np.any(mask&~prior))
                self.assertTrue(np.array_equal(mask,d>=s))
                self.assertTrue(np.array_equal(prior^mask,cut));prior=mask
    def test_constraints_and_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            image=np.array([[[245,238,211],[205,110,80],[37,48,45]],
                            [[248,239,213],[4,5,3],[227,180,105]]],dtype='uint8')
            Image.fromarray(image).save(tmp/'goal.png')
            for name,a in [('p',[[0,255,0],[0,0,0]]),('d',[[255,0,0],[0,0,0]])]:
                Image.fromarray(np.array(a,dtype='uint8')).save(tmp/(name+'.png'))
            args=[sys.executable,'-B','build.py','fit',str(tmp/'goal.png'),'--inks','5','--paper-mask',str(tmp/'p.png'),
                  '--final-mask',str(tmp/'d.png'),'--out',str(tmp/'cut')]
            sub=subprocess.run(args,capture_output=True,check=True,text=True)
            self.assertEqual(len(json.loads(sub.stdout)['order']),5)
            d=np.array(Image.open(tmp/'cut/depth.png'))
            self.assertEqual((d[0,0],d[0,1]),(5,0))
            reconstructed=sum(mask.astype('uint8') for _,mask in read_cuts(tmp/'cut',3,2,5))
            self.assertTrue(np.array_equal(d,reconstructed))
            args[args.index(str(tmp/'d.png'))]=str(tmp/'p.png')
            args[-1]=str(tmp/'overlap')
            self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)
            self.assertFalse((tmp/'overlap').exists())
    def test_optional_singleton_merging_preserves_locked_cells(self):
        from press import soften_single_cells, palette, INKS
        d=np.ones((5,7),dtype='uint8');d[2,2]=0;d[2,4]=0
        target=palette(INKS)[d].copy()
        target[2,2]=target[2,4]=(palette(INKS)[0]+palette(INKS)[1])/2
        locks=np.zeros_like(d,dtype=bool);locks[2,4]=True
        out,count=soften_single_cells(d,target,INKS,locks,1)
        self.assertEqual(count,1)
        self.assertEqual(out[2,2],1)
        self.assertEqual(out[2,4],0)
    def test_zero_registration_histories(self):
        from witness import trace
        d=np.arange(5,dtype='uint8')[None,:]
        self.assertEqual(trace(d,[(0,0)]*4).tolist(),[[0,1,3,7,15]])

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(PressChecks)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():sys.exit(1)
    print(json.dumps(dict(tests=result.testsRun,**replay()),indent=2))
