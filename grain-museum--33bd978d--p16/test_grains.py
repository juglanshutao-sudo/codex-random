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
