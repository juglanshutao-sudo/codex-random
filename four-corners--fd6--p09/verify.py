"""Exercise the shipped files and CLI. Verification additionally needs PyMuPDF and ffmpeg."""
from collections import Counter
import io
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

import fitz
import numpy as np
from music import PARTS, ROOT, load_score

CLI = [sys.executable, str(ROOT / 'four_corners.py')]


def unpack_mid(path):
    """Small read-only oracle for explicit-status SMF files as exported by this edition."""
    stream = io.BytesIO(path.read_bytes())
    assert stream.read(4) == b'MThd'
    header = struct.unpack('>IHHH', stream.read(10))
    assert header[:2] == (6, 1)
    def vlq(track):
        n = 0
        while True:
            b = track.read(1)[0]
            n = n*128+(b&127)
            if b < 128:
                return n
    tracks = []
    for _ in range(header[2]):
        assert stream.read(4) == b'MTrk'
        data = io.BytesIO(stream.read(int.from_bytes(stream.read(4),'big')))
        starts, stops, metas, at = [], [], {}, 0
        while data.tell() < len(data.getbuffer()):
            at += vlq(data)
            status = data.read(1)[0]
            if status == 255:
                kind = data.read(1)[0]
                metas[kind] = data.read(vlq(data))
            elif status >> 4 == 12:
                data.read(1)
            else:
                assert status >> 4 in (8, 9)
                pitch, vel = data.read(2)
                (starts if status >> 4 == 9 and vel else stops).append((at,pitch))
        assert 47 in metas
        tracks.append((starts,stops,at,metas))
    assert not stream.read()
    return header,tracks


class EditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.temp.name)
        cls.bars = load_score()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_cli(self, *args):
        subprocess.run([*CLI,*args],check=True,stdout=subprocess.DEVNULL)

    def test_01_form_and_ranges(self):
        for part, entry, shift, expected_range in (
            ('tenor',5,0,(1,6)),('bass',6,-7,(-6,-2)),
            ('treble',7,7,(7,12)),('alto',8,4,(3,9))):
            phrase = [n for b in self.bars[entry-1:entry+1] for n in b[part]]
            self.assertEqual([(n.degree-shift,n.ticks) for n in phrase],
                             [(1,3),(2,1),(3,2),(5,2),(4,4),(3,2),(1,2)])
            self.assertTrue(all(n.degree is None for b in self.bars[4:entry-1] for n in b[part]))
            degrees = [n.degree for b in self.bars for n in b[part] if n.degree is not None]
            self.assertEqual((min(degrees),max(degrees)), expected_range)
            self.assertIsNotNone(self.bars[0][part][0].degree)
            self.assertEqual(self.bars[-1][part][0].ticks,8)

    def test_02_pdf_heads_and_labels(self):
        # Read the actual vector paths; the open/filled pattern encodes note lengths.
        shapes={('l',)*3:'fa',('l',)*4:'mi',('c',)*4:'sol',('re',):'la'}
        for key in ('G3','D3','Gb3','A3'):
            pdf=self.out/f'{key}.pdf'
            self.run_cli('score',pdf,'--tonic',key)
            if key == 'G3':
                self.assertEqual(pdf.read_bytes(), (ROOT/'demo/four-corners.pdf').read_bytes())
            with fitz.open(pdf) as pages:
                self.assertEqual(len(pages),2)
                for i,page in enumerate(pages):
                    notes = [n for start in (8*i,8*i+4) for part in PARTS
                             for bar in self.bars[start:start+4] for n in bar[part] if n.degree is not None]
                    expected = [('fa','sol','la','fa','sol','la','mi')[(n.degree-1)%7] for n in notes]
                    patterns = [p for p in page.get_drawings() if p['type']=='fs' and p['rect'].y0>100]
                    self.assertEqual([shapes[tuple(it[0] for it in p['items'])] for p in patterns],expected)
                    self.assertEqual([p['fill'] == (1.,1.,1.) for p in patterns],[n.ticks>=4 for n in notes])
                    words=Counter(w[4] for w in page.get_text('words'))
                    for s,count in Counter(expected).items():
                        self.assertEqual(words[s], count+1)  # one legend sample
                    self.assertEqual(tuple(page.rect), (0,0,612,792))

    def test_03_midi_cues_durations_transposition(self):
        h, orig = unpack_mid(ROOT/'demo/four-corners.mid')
        self.assertEqual(h,(6,1,5,240))
        self.assertEqual(orig[0][3][81],(625000).to_bytes(3,'big'))
        f=self.out/'Eb.mid'
        self.run_cli('midi',f,'--tonic','Eb3','--bpm','72')
        h,other=unpack_mid(f)
        self.assertEqual(other[0][3][89],b'\xfd\0')
        for i,part in enumerate(PARTS,1):
            start,stop,last,meta=orig[i]
            self.assertEqual(meta[3],part.capitalize().encode())
            self.assertEqual((last,other[i][2]),(15360,15360))
            self.assertEqual(other[i][0],[(t,n-4) for t,n in start])
            expected=[(m*960+n.onset*120,(m*8+n.onset+n.ticks)*120)
                      for m,b in enumerate(self.bars) for n in b[part] if n.degree is not None]
            self.assertEqual(list(zip([t for t,_ in start],[t for t,_ in stop])),expected)
            self.assertEqual([n for _,n in start],[n for _,n in stop])
        self.assertEqual([t[0][-1][1] for t in orig[1:]],[67,59,55,43])

    def test_04_audio_excerpt(self):
        f=self.out/'clip.wav'
        self.run_cli('audio',f,'--part','bass','--tonic','A3','--bpm','120','--from-bar','5','--to-bar','6')
        with wave.open(str(f)) as wav:
            self.assertEqual(wav.getnframes(),22050*6)
            self.assertEqual(wav.getnchannels(),2)
            x=np.frombuffer(wav.readframes(wav.getnframes()),'<i2').reshape(-1,2).mean(axis=1)
        # 2 s pitch/count-in, 2 s rest with four cue taps, bass A2 at 4 s.
        for t in (2,2.5,3,3.5):
            self.assertGreater(abs(x[round(t*22050):round((t+.055)*22050)]).max(),1000)
            self.assertEqual(abs(x[round((t+.065)*22050):round((t+.4)*22050)]).max(),0)
        signal=x[round(4.1*22050):round(4.6*22050)]
        pitch=np.fft.rfftfreq(signal.size,1/22050)[np.argmax(abs(np.fft.rfft(signal*np.hanning(signal.size))))]
        self.assertAlmostEqual(pitch,110,delta=1)
        self.run_cli('audio',f,'--part','bass','--from-bar','5','--to-bar','5','--no-cues')
        with wave.open(str(f)) as wav:
            self.assertFalse(any(wav.readframes(wav.getnframes())))

    def test_05_invalid_range_preserves_destination(self):
        f=self.out/'keep'
        f.write_bytes(b'old edition')
        proc=subprocess.run([*CLI,'audio',f,'--from-bar','7','--to-bar','2'],capture_output=True)
        self.assertEqual(proc.returncode,2)
        self.assertEqual(f.read_bytes(),b'old edition')


    def test_06_rehearsal_exchange(self):
        path = self.out/'exchange.wav'
        self.run_cli('rehearse',path,'--part','tenor','--from-bar','5','--to-bar','6',
                     '--bpm','120','--cycles','2')
        with wave.open(str(path)) as wav:
            x=np.frombuffer(wav.readframes(wav.getnframes()),'<i2').reshape(-1,2)
        self.assertEqual(len(x),22050*24)
        guided, opened, again_guided, again_opened = np.split(x,4)
        np.testing.assert_array_equal(guided,again_guided)
        np.testing.assert_array_equal(opened,again_opened)
        np.testing.assert_array_equal(guided[:44100],opened[:44100]) # same pitch and count-in
        self.assertGreater(abs(guided[44100:88200]).max(),4000)
        self.assertEqual(abs(opened[44100:88200]).max(),0) # only tenor sings bar 5
        self.assertGreater(abs(opened[88200:]).max(),4000) # bass remains in bar 6
        # First bass note in bar 6 is G2. The open seat should have no tenor C4 here.
        segment=opened[round(4.1*22050):round(4.6*22050)].mean(axis=1)
        bins=abs(np.fft.rfft(segment*np.hanning(len(segment))))
        hz=np.fft.rfftfreq(len(segment),1/22050)
        self.assertAlmostEqual(hz[np.argmax(bins)],98,delta=1)
        self.assertLess(bins[np.abs(hz-261.6).argmin()],bins.max()*.005)

    def test_07_rehearsal_options_and_bounds(self):
        path=self.out/'mode.wav'
        for mode in ['guided','open']:
            self.run_cli('rehearse',path,'--part','alto','--passes',mode,
                         '--tonic','Eb3','--bpm','137','--cycles','1')
            with wave.open(str(path)) as wav:
                self.assertEqual(wav.getnframes(),round(22050*6*4*60/137))
        original=path.read_bytes()
        for opts in [['--from-bar','5','--to-bar','7'],['--cycles','9']]:
            res=subprocess.run([*CLI,'rehearse',path,'--part','alto',*opts],capture_output=True)
            self.assertNotEqual(res.returncode,0)
            self.assertEqual(path.read_bytes(),original)

    def test_08_print_spacing(self):
        from evidence.spacing import measure
        data=measure(ROOT/'demo/four-corners.pdf')
        self.assertGreater(data['tenor_bar_5']['clearance_pt'],8)
        self.assertGreater(data['tenor_bar_14']['clearance_pt'],8)
        self.assertEqual(data['octave_size_pt'],11)


if __name__=='__main__':
    unittest.main(verbosity=2)
