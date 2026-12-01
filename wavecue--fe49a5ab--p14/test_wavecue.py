"""Black-box RIFF replay and independent integer/seam oracles."""
import hashlib
import itertools
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import wave

import numpy as np

from pcm import Audio, decode, encode
from search import select

ROOT = Path(__file__).parent
FLUTE = ROOT/'examples/flute-g6.wav'


def cli(*args):
    return subprocess.run([sys.executable, '-B', str(ROOT/'wavecue.py'), *map(str,args)],
                          capture_output=True, text=True)


def readwav(p):
    with wave.open(str(p), 'rb') as f:
        ch, width, hz, frames, *_ = f.getparams()
        raw = f.readframes(frames)
    values = [int.from_bytes(raw[i:i+width], 'little', signed=width!=1)-(128 if width==1 else 0)
              for i in range(0,len(raw),width)]
    return hz, width, np.array(values).reshape(-1,ch)


class WaveTests(unittest.TestCase):
    def test_integer_packing_all_widths(self):
        for w in [1,2,3,4]:
            scale=2**(8*w-1)
            values=[-scale,-1,0,1,scale-1,-scale+1]
            raw = b''.join((x+(128 if w==1 else 0)).to_bytes(w,'little',signed=w!=1) for x in values)
            with TemporaryDirectory() as td:
                p=Path(td)/'a.wav'
                with wave.open(str(p),'wb') as f:
                    f.setparams((2,w,12345,0,'NONE','')); f.writeframes(raw)
                sample=decode(p.read_bytes())
                self.assertEqual(sample.samples.ravel().tolist(),values)
                p.write_bytes(encode(sample))
                rate,width,reopen=readwav(p)
                self.assertEqual((rate,width),(12345,w))
                self.assertEqual(reopen.tolist(),[values[i:i+2] for i in (0,2,4)])

    def test_window_and_activity_errors(self):
        dc=Audio(8000,2,np.full((700,2),631,dtype=np.int16))
        for a,b,fade in [((0,1),(650,700),0),((-1,2),(100,101),0),
                         ((10,20),(15,30),0),((10,20),(35,45),8),
                         ((20,10),(100,200),0),((0,3),(20,33),1)]:
            with self.subTest(a=a,b=b), self.assertRaises(ValueError):
                select(dc,a,b,fade)
        s=np.zeros((200,2),dtype=np.int16)
        s[31:90,1]=1200*(-1)**np.arange(59)
        s[100:160,1]=1200*(-1)**np.arange(60)
        a,b,_=select(Audio(8000,2,s),(0,40),(140,200))
        self.assertGreater(s[a:a+64,1].std(),8)
        self.assertGreater(s[b-64:b,1].std(),8)

    def test_odd_unsigned_eof_and_invalid_headers(self):
        a=Audio(44100,1,np.array([[-128],[0],[127]],dtype='i2'))
        raw=encode(a)
        self.assertEqual(struct.unpack_from('<I',raw,4)[0]+8,len(raw))
        self.assertEqual(raw[-4:],bytes([0,128,255,0]))
        for bad in [raw[:-2],raw[:20],raw[:20]+b'\x03\0'+raw[22:]]:
            with self.assertRaises(ValueError): decode(bad)

    def test_independent_nearest_pair(self):
        rng=np.random.default_rng(41)
        for channels in (1,2,4):
            vals=rng.integers(-1800,1800,(320,channels),dtype=np.int32)
            src=Audio(8000,2,vals)
            a,b,data=select(src,(37,52),(210,230))
            offsets=(-24,-12,-6,-3,2,5,11,23)
            def score(pair):
                i,j=pair
                v=vals.astype(float)
                di,dj=v[i+1]-v[i],v[j-1]-v[j-2]
                terms=(v[i]-v[j-1]-(di+dj)/2)**2+(di-dj)**2
                for o in offsets: terms+=(v[i+o]-v[j+o])**2/len(offsets)
                return np.sqrt(terms.mean())/32768
            expected=min(itertools.product(range(37,53),range(210,231)),key=score)
            self.assertEqual((a,b),expected)
            self.assertAlmostEqual(data['score'],score(expected),13)

    def test_real_flute_exports_frames_and_endpoints(self):
        with TemporaryDirectory() as td:
            for fade in (0,64):
                out=Path(td)/str(fade)
                run=cli('cut',FLUTE,'--start','3800:4050','--end','7850:8100','--fade',fade,'-o',out)
                self.assertEqual(run.returncode,0,run.stderr)
                ledger=json.loads((out/'ledger.json').read_text())
                hz,w,original=readwav(FLUTE)
                hz2,w2,actual=readwav(out/'loop.wav')
                self.assertEqual((hz,w),(hz2,w2))
                a,b=ledger['source_start'],ledger['source_end_exclusive']
                if fade:
                    expected=original[a+fade:b-fade].tolist()
                    for k in range(fade):
                        numerator=(fade-1-k)*int(original[b-fade+k,0])+k*int(original[a+k,0])
                        expected.append([round(numerator/(fade-1))])
                else:
                    expected=original[a:b].tolist()
                self.assertEqual(actual.tolist(),expected)
                self.assertEqual(len(actual),b-a-fade)
                self.assertEqual(hashlib.sha256((out/'loop.wav').read_bytes()).hexdigest(),ledger['output']['sha256'])
                self.assertEqual(ledger['exported_seam']['jump_lsb'],(actual[0]-actual[-1]).tolist())
                self.assertEqual(cli('cut',FLUTE,'--start','1:2','--end','20:22','-o',out).returncode,2)

    def test_full_file_boundaries(self):
        _,_,v=readwav(FLUTE)
        a,b,diag=select(Audio(22500,2,v),(0,0),(len(v),len(v)))
        self.assertEqual((a,b),(0,len(v)))
        self.assertEqual(diag['context_offsets'],[])



class OverlapSearchTests(unittest.TestCase):
    def test_reviewed_periodic_tone_independent_pcm_reopen(self):
        with TemporaryDirectory() as td:
            src=Path(td)/'tone.wav'
            x=np.rint(24000*np.sin(2*np.pi*np.arange(512)/64)).astype('<i2')
            with wave.open(str(src),'wb') as writer:
                writer.setparams((1,2,16000,0,'NONE','')); writer.writeframes(x.tobytes())
            out=Path(td)/'export'
            self.assertEqual(cli('cut',src,'--start','64:64','--end','288:320','--fade',32,'-o',out).returncode,0)
            ledger=json.loads((out/'ledger.json').read_text())
            self.assertEqual((ledger['source_start'],ledger['source_end_exclusive']),(64,288))
            _,_,y=readwav(out/'loop.wav')
            np.testing.assert_array_equal(np.tile(y[:,0],3),np.tile(x[96:160],9))

    def test_low_amplitude_dc_offset_invariance(self):
        x=np.tile([-3,3],256).astype(np.int32)[:,None]
        for bias in (0,2**30,-2**30):
            a,b,diag=select(Audio(22500,4,x+bias),(64,64),(288,320),32,-190)
            self.assertEqual((a,b),(64,288))
            self.assertEqual(diag['active_ends'],33)
            with self.assertRaises(ValueError):
                select(Audio(22500,4,np.full_like(x,bias)),(64,64),(288,320),32,-190)

    def test_overlap_vs_direct_three_channel_oracle(self):
        rng=np.random.default_rng(314)
        v=rng.integers(-30000,30000,(520,3),dtype=np.int16)
        for fade in (2,9,35,79):
            a,b,diag=select(Audio(16000,2,v),(32,49),(320,341),fade)
            def score(pair):
                a,b=pair
                d=(v[a:a+fade].astype(float)-v[b-fade:b])/32768.
                return np.sqrt((d**2).mean()+(np.diff(d,axis=0)**2).mean())
            best=min(itertools.product(range(32,50),range(320,342)),key=score)
            self.assertEqual((a,b),best)
            self.assertAlmostEqual(diag['score'],score(best))

class AuditionTests(unittest.TestCase):
    def test_preview_reopens_each_cycle_and_reports_actual_power(self):
        with TemporaryDirectory() as td:
            d=Path(td)
            cut=cli('cut',FLUTE,'--start','3800:4050','--end','7850:8100','--fade',64,'-o',d/'bundle')
            self.assertEqual(cut.returncode,0,cut.stderr)
            play=cli('audition',FLUTE,d/'bundle','--cycles',3,'-o',d/'play.wav')
            self.assertEqual(play.returncode,0,play.stderr)
            _,_,loop=readwav(d/'bundle/loop.wav'); _,_,preview=readwav(d/'play.wav')
            np.testing.assert_array_equal(preview,np.tile(loop,(3,1)))
            report=json.loads(play.stdout)
            self.assertEqual(report['preview_frames'],len(preview))
            rms=float(np.sqrt(np.mean((loop[-64:,0].astype(float))**2)))
            self.assertAlmostEqual(report['overlap']['rendered_rms_lsb'][0],rms)
            self.assertTrue(0 < report['overlap']['rms_ratio'][0] <= 1.001)
            self.assertEqual(cli('audition',FLUTE,d/'bundle','-o',d/'play.wav').returncode,2)
            loopfile=d/'bundle/loop.wav'; data=bytearray(loopfile.read_bytes()); data[-1]^=1
            loopfile.write_bytes(data)
            self.assertEqual(cli('audition',FLUTE,d/'bundle','-o',d/'bad.wav').returncode,2)
            self.assertFalse((d/'bad.wav').exists())

    def test_dry_preview_and_incorrect_source(self):
        with TemporaryDirectory() as td:
            d=Path(td)
            cut=cli('cut',FLUTE,'--start','3900:3900','--end','7954:7954','-o',d/'bundle')
            self.assertEqual(cut.returncode,0,cut.stderr)
            self.assertIsNone(json.loads(cli('audition',FLUTE,d/'bundle','--cycles',2,'-o',d/'dry.wav').stdout)['overlap'])
            bad=cli('audition',d/'dry.wav',d/'bundle','-o',d/'wrong.wav')
            self.assertEqual(bad.returncode,2)
            self.assertIn('source WAV does not match',bad.stderr)


if __name__=='__main__': unittest.main()
