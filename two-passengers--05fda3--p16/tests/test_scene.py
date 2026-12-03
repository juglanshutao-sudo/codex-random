import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from render import build, geometry, load_materials, project, validate
from foley import create_materials

def energy(x):
    return np.sum(x*x)

class Scene(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.score = json.loads((ROOT/"score.json").read_text())
        cls.dry, _ = load_materials(cls.score, ROOT/"materials")

    def test发行音轨逐样本重现(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            with contextlib.redirect_stdout(io.StringIO()):
                build(self.score,ROOT/"materials",out)
            for f in ("side-A.wav","side-B.wav","side-witness.csv"):
                self.assertEqual((out/f).read_bytes(),(ROOT/"demo"/f).read_bytes())
            for label in "AB":
                fs, pcm = wavfile.read(out/f"side-{label}.wav")
                self.assertEqual((fs,pcm.shape),(24000,(360000,2)))
                self.assertTrue(np.all(pcm[-32:]==0))
                self.assertGreater(energy(pcm.astype(float)),1e5)

    def test素材重建(self):
        with tempfile.TemporaryDirectory() as d:
            create_materials(d)
            for ev in self.score["events"]:
                f=ev["file"]
                self.assertEqual((Path(d)/f).read_bytes(),(ROOT/"materials"/f).read_bytes())

    def test合法输入和坏输入(self):
        validate(self.score)
        for target,key,value in (("event","start",-1),("event","length",20),
                                 ("event","path",[[0,0,0],[0,1,1]]),("event","side","unknown"),
                                 ("event","file","../door.wav"),("door","sealed_at",2)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                s=copy.deepcopy(self.score)
                obj=s["events"][0] if target=="event" else s["door"]
                obj[key]=value
                validate(s)
        with self.assertRaisesRegex(ValueError,"未知事件"):
            build(self.score,ROOT/"materials",Path("/unused"),"missing")
        with tempfile.TemporaryDirectory() as d, self.assertRaises(FileNotFoundError):
            load_materials(self.score,Path(d))

    def test损坏素材拒收(self):
        with tempfile.TemporaryDirectory() as d:
            wavfile.write(Path(d)/"steps.wav",24000,np.zeros(11,np.int16))
            with self.assertRaisesRegex(ValueError,"长度"):
                load_materials(self.score,Path(d))

    def pulse_entities(self,x):
        def entity(pos):
            return {"frame":"platform","path":[[0,pos,0],[15,pos,0]],"side":"platform"}
        return {**entity(x),"start":0,"level":1}, entity(0)

    def test脉冲传播距离能量左右镜像(self):
        fs=self.score["sample_rate"]
        t=np.arange(1200)/fs
        # Extra padding on both sides permits fractional-sample interpolation.
        dry=np.zeros(64)
        dry[12]=1.
        events = [self.pulse_entities(x) for x in (1,6,-1)]
        a,b,c=[project(self.score,e,l,dry,t) for e,l in events]
        ia,ib=[np.argmax(np.sum(q*q,axis=1)) for q in (a,b)]
        self.assertAlmostEqual(ia,12+fs/343,delta=1)
        self.assertAlmostEqual(ib-ia,5*fs/343,delta=1)
        np.testing.assert_allclose(a[:,::-1],c,atol=1e-14)
        self.assertGreater(energy(a),energy(b)*5)
        self.assertGreater(energy(a[:,1]),energy(a[:,0])*100)
        np.testing.assert_array_equal(a,project(self.score,*events[0],dry,t))

    def test移动接收者的解析抵达时刻(self):
        e,l=self.pulse_entities(0)
        l["path"]=[[0,1,0],[15,31,0]]
        emission=np.array([0.,5.,12.])
        arrival,*_=geometry(self.score,e,l,emission)
        expected=(emission+1/343)/(1-2/343)
        np.testing.assert_allclose(arrival,expected,atol=1e-9,rtol=0)

    def test关门仅衰减跨侧(self):
        e,l=self.pulse_entities(1)
        e["start"]=8.
        fs=self.score["sample_rate"]
        x=np.arange(fs//2)/fs
        t=8+x
        def loss(f):
            tone=np.sin(2*np.pi*f*x)
            ref = project(self.score,e,l,tone,t)
            through = project(self.score,e,{**l,"side":"train"},tone,t)
            mask=t>8.03
            return 10*np.log10(energy(through[mask])/energy(ref[mask]))
        self.assertLess(loss(4000)-loss(200),-8)
        self.assertAlmostEqual(loss(200),20*np.log10(.23),delta=.3)
        e["side"]="threshold"
        np.testing.assert_array_equal(project(self.score,e,l,x,t),
                                      project(self.score,e,{**l,"side":"train"},x,t))

    def test成品末段反向线索与单声道(self):
        s=self.score
        t=np.arange(round(s["sample_rate"]*s["duration"]))/s["sample_rate"]
        for name,mask,near,far in (("wheels",(t>=13.5)&(t<14.8),"B","A"),
                                    ("steps",(t>=10.3)&(t<13.5),"A","B")):
            ev=next(e for e in s["events"] if e["id"]==name)
            a,b=[project(s,ev,s["listeners"][label],self.dry[name],t)[mask] for label in (near,far)]
            for am,bm in ((a,b),(a.mean(axis=1),b.mean(axis=1))):
                self.assertGreater(10*np.log10(energy(am)/energy(bm)),9)

if __name__=="__main__":
    unittest.main()
