import itertools
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.io import wavfile

import museum as m


class MuseumTests(unittest.TestCase):
    def test_bands_separate_sources_even_at_equal_level(self):
        t = np.arange(1024) / 16000
        waves = np.array([np.sin(2*np.pi*f*t) for f in (200, 240, 3400)])
        features, rms = m.describe(waves, 16000)
        self.assertLess(np.linalg.norm(features[0]-features[1]), np.linalg.norm(features[0]-features[2]))
        self.assertTrue(np.allclose(rms, .7071, atol=.01))

    def test_sequence_is_global_minimum(self):
        costs = np.array([[0., .07, .9], [.09, .0, .5], [.9, .4, 0.]])
        candidates = np.tile(np.arange(3), (3, 1))
        tracks = np.array([0, 0, 1])
        starts = np.array([0, 4, 0])
        got = m.sequence(costs, candidates, tracks, starts, 4, 0.17, 0.26)
        def total(path):
            result = sum(costs[i, p] for i,p in enumerate(path))
            for a,b in zip(path, path[1:]):
                if a == b: result += .26
                elif tracks[a] != tracks[b]: result += .17
                else: result += .17 * min(1, abs(starts[b]-starts[a]-4)/16)
            return result
        self.assertAlmostEqual(total(got), min(map(total, itertools.product(range(3), repeat=3))))

    def test_silent_and_short_target_retains_length_and_source(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            wavfile.write(folder/'short.wav',8000,np.array([100,200,-100,250],np.int16))
            wavfile.write(folder/'silence.wav',11025,np.zeros(15,np.int16))
            score=m.build(folder/'silence.wav',[folder/'short.wav'],folder/'new')
            rate, audio = wavfile.read(folder/'new/mosaic.wav')
            self.assertEqual((rate,len(audio)),(11025,15))
            self.assertEqual(max(abs(audio)),0)
            self.assertEqual(score['events'][0]['source'],None)
            self.assertRaises(ValueError,m.build,folder/'silence.wav',[folder/'short.wav'],folder/'new')

    def test_rejects_silent_library(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            wavfile.write(folder/'s.wav',8000,np.zeros(800,np.int16))
            self.assertRaisesRegex(ValueError,"audible",m.build,folder/'s.wav',[folder/'s.wav'],folder/'out')

class EnvelopeTests(unittest.TestCase):
    def test_short_rests_and_articulation_survive(self):
        rate=16000
        time=np.arange(rate)/rate
        src=.3*np.sin(2*np.pi*250*time)
        phrase=np.zeros(rate)
        for start in (.09,.21,.5,.61,.735):
            pos=round(start*rate)
            n=round(.041*rate)
            phrase[pos:pos+n]=src[pos:pos+n]*np.sin(np.linspace(0,np.pi,n))
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            for name,sound in [('target',phrase),('reed',src)]:
                wavfile.write(folder/f'{name}.wav',rate,np.rint(32767*sound).astype('int16'))
            renders=[]
            for contour in ('grain','detail'):
                m.build(folder/'target.wav',[folder/'reed.wav'],folder/contour,contour=contour)
                renders.append(wavfile.read(folder/contour/'mosaic.wav')[1].astype(float))
            silent=np.abs(phrase)<1e-8
            err=[np.mean(y[silent]**2) for y in renders]
            self.assertLess(err[1],err[0]*.05)
            self.assertGreater(np.sqrt(np.mean(renders[1][~silent]**2)),1000)

class ShortTargetTests(unittest.TestCase):
    def test_single_active_sample_can_select_an_audible_part_of_a_donor(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            wavfile.write(folder/'target.wav',8000,np.array([12345],np.int16))
            wavfile.write(folder/'source.wav',16000,np.r_[np.zeros(100),np.full(800,16384)].astype(np.int16))
            score=m.build(folder/'target.wav',[folder/'source.wav'],folder/'render')
            result=wavfile.read(folder/'render/mosaic.wav')[1]
            self.assertEqual(len(result),1)
            self.assertGreater(abs(int(result[0])),12000)
            self.assertEqual(score['grain'],1)
