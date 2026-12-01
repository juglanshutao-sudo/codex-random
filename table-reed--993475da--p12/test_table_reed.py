"""End-to-end acceptance checks, independent projections and malformed-bank cases."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

import numpy as np
from scipy.io import wavfile

import table_reed as tr

HERE = Path(__file__).resolve().parent


def projection(x, h):
    theta = 2*np.pi*h*np.arange(len(x))/len(x)
    return 2j * np.dot(x, np.exp(-1j*theta)) / len(x)


class Workshop(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.recipe = {"format":"table-reed/1", "name":"Probe", "size":256, "keys":[
            {"name":"A","at":0,"partials":[[1,.33,350],[3,.21,70],[7,.35,13]]},
            {"name":"B","at":1,"partials":[[1,.33,10],[3,.21,-110]]}]}
        self.source = self.root / "source.json"
        tr.dump(self.source, self.recipe)
        self.bank = self.root / "bank"

    def cli(self,*args, success=True):
        proc = subprocess.run([sys.executable, HERE / "table_reed.py", *map(str,args)],
                              capture_output=True,text=True)
        self.assertEqual(proc.returncode == 0, success, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return proc

    def test_public_roundtrip_and_no_overwrite(self):
        self.cli("build",self.source,self.bank,"--frames",5)
        self.assertIn("verified 5",self.cli("audit",self.bank).stdout)
        recovered = self.root / "recover.json"
        self.cli("import-wave",self.bank/"packed.wav",recovered)
        second = self.root / "second"
        self.cli("build",recovered,second)
        _, original = tr.open_bank(self.bank)
        _, restored = tr.open_bank(second)
        self.assertLess(np.max(abs(original-restored)), 2/tr.PCM)
        self.cli("build",self.source,self.bank,success=False)
        self.cli("import-wave",self.bank/"packed.wav",recovered,success=False)
        output = self.root / "pitch.wav"
        self.cli("scan",second,output,"--hz",500,"--seconds",.12)
        with wave.open(str(output)) as f:
            self.assertEqual((f.getnframes(),f.getframerate(),f.getsampwidth()),(5760,48000,3))
        self.cli("scan",second,output,success=False)

    def test_signed_phase_morph_and_single_cycle_seam(self):
        tr.build(self.source,self.bank,5)
        _, data = tr.open_bank(self.bank)
        coefficients = projection(data[0],7)
        self.assertAlmostEqual(abs(coefficients),.35,places=7)
        self.assertAlmostEqual(np.angle(coefficients,deg=True),13,places=5)
        self.assertLess(abs(projection(data[2],3)),1e-7)
        self.assertAlmostEqual(abs(projection(data[2],1)),.33*np.cos(np.deg2rad(10)),places=7)
        # Compare samples on both sides of wrap to the periodic function, including n=256.
        n = np.arange(251,262)
        truth = sum(a*np.sin(2*np.pi*h*n/256+np.deg2rad(p)) for h,a,p in self.recipe["keys"][0]["partials"])
        self.assertLess(np.max(abs(truth-data[0,n%256])),.501/tr.PCM)

    def test_phase_never_retriggers_at_morph_keys(self):
        tr.build(self.source,self.bank,5)
        _, data = tr.open_bank(self.bank)
        x,_,_ = tr.oscillate(data,173.3,.19,16000,.9,.1,0)
        indices = np.arange(len(x))
        phase = 2*np.pi*indices*173.3/16000
        f = np.linspace(.9,.1,len(x))
        voice = [sum(a*np.sin(h*phase+np.deg2rad(p)) for h,a,p in k["partials"]) for k in self.recipe["keys"]]
        self.assertLess(np.max(abs(x-((1-f)*voice[0]+f*voice[1]))),2e-7)

    def test_prune_fold_and_exact_nyquist(self):
        tr.build(self.source,self.bank)
        _, data = tr.open_bank(self.bank)
        x,limit,_ = tr.oscillate(data,5000,1,48000,0,0,0)
        self.assertEqual(limit,4)
        self.assertLess(abs(projection(x,13000)),1e-8)
        self.assertAlmostEqual(abs(projection(x,15000)),.21,places=6)
        y,limit,_ = tr.oscillate(data,8000,1,48000,0,0,0)
        self.assertEqual(limit,2)
        self.assertLess(abs(projection(y,24000)),1e-8)

    def test_shared_headroom_silence_and_dc_nyquist(self):
        r = copy.deepcopy(self.recipe)
        r["keys"][0].update(partials=[], dc=2, nyquist_cos=.5)
        r["keys"][1].update(partials=[], dc=0)
        tr.dump(self.source,r)
        tr.build(self.source,self.bank,3)
        info,data = tr.open_bank(self.bank)
        self.assertAlmostEqual(info["common_gain"],.4,places=6)
        self.assertLess(np.max(abs(data[1]-.5*data[0])),1/tr.PCM)
        self.assertEqual(np.max(abs(data[-1])),0)
        out = self.root/"r.json"
        tr.recover(self.bank/"packed.wav",out,None,-120)
        self.assertAlmostEqual(tr.load(out)["keys"][0]["dc"],.8,places=6)

    def test_unmarked_float_input_requires_size_and_whole_cycles(self):
        x=np.arange(255,dtype=np.float32)
        path=self.root/"external.wav"
        wavfile.write(path,44100,np.sin(2*np.pi*x/64).astype(np.float32)*.9)
        out=self.root/"external.json"
        with self.assertRaisesRegex(ValueError,"--size"):
            tr.recover(path,out,None,-120)
        with self.assertRaisesRegex(ValueError,"whole cycles"):
            tr.recover(path,out,64,-120)
        wavfile.write(path,22050,np.sin(2*np.pi*np.arange(64)/64).astype(np.float32)*.9)
        tr.recover(path,out,64,-120)
        p=tr.load(out)["keys"][0]["partials"]
        self.assertEqual(len(p),1)
        self.assertAlmostEqual(p[0][1],.9,places=6)

    def test_corrupt_individual_frame_stops_scan(self):
        tr.build(self.source,self.bank)
        single=self.bank/"frames/000.wav"
        b=bytearray(single.read_bytes())
        b[-5] ^= 2
        single.write_bytes(b)
        result=self.cli("scan",self.bank,self.root/"wrong.wav",success=False)
        self.assertIn("differs",result.stderr)
        self.assertFalse((self.root/"wrong.wav").exists())

    def test_validation_of_ambiguous_inputs(self):
        for key,value in [("at",.5),("partials",[[1,1,0],[1,.1,2]]),
                          ("partials",[[128,.3,0]]),("partials",[[2,float("nan"),2]])]:
            with self.subTest(key=key,value=value):
                r=copy.deepcopy(self.recipe)
                r["keys"][0][key]=value
                with self.assertRaises(ValueError):
                    tr.recipe_coeffs(r)
        wavfile.write(self.root/"stereo.wav",44100,np.zeros((256,2),dtype=np.int16))
        with self.assertRaisesRegex(ValueError,"mono"):
            tr.recover(self.root/"stereo.wav",self.root/"bad.json",256,-100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
