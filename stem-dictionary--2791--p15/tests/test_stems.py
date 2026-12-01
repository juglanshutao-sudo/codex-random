import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]


def command(*args):
    return subprocess.run([sys.executable, str(ROOT / 'stems.py'), *map(str, args)],
                          capture_output=True, text=True, check=False)


class AudioWorkflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p = Path(self.tmp.name)
        self.rate = 8000
        t = np.arange(4799) / self.rate
        self.a = (.31 * np.sin(2 * np.pi * 250 * t)).astype('f4')
        self.b = (.22 * np.sin(2 * np.pi * 1000 * t)).astype('f4')
        for label, x in [('low', self.a), ('high', self.b)]:
            (self.p / 'train' / label).mkdir(parents=True)
            wavfile.write(self.p / 'train' / label / 'solo.wav', self.rate, x)
        self.model = self.p / 'model.npz'
        self.mix = self.p / 'mix.wav'
        self.out = self.p / 'out'

    def ok(self, *args):
        p = command(*args)
        self.assertEqual(p.returncode, 0, p.stderr)

    def train(self):
        self.ok('train', self.p / 'train', self.model)

    def split(self, x):
        wavfile.write(self.mix, self.rate, x.astype('f4'))
        self.ok('separate', self.model, self.mix, self.out)

    def test_fresh_process_can_reopen_without_examples_or_truth(self):
        self.train()
        (self.p / 'train').rename(self.p / 'removed')
        ref = np.roll(self.a, 140)
        self.split(ref + self.b)
        low = wavfile.read(self.out / 'low.wav')[1]
        high = wavfile.read(self.out / 'high.wav')[1]
        np.testing.assert_allclose(low + high, ref + self.b, atol=2e-6)
        self.assertLess(np.linalg.norm(low - ref), .3 * np.linalg.norm(ref))
        report = json.loads((self.out / 'report.json').read_text())
        self.assertEqual(report['samples'], len(ref))

    def test_identical_labels_split_symmetrically(self):
        wavfile.write(self.p / 'train/high/solo.wav', self.rate, self.a)
        self.train()
        self.split(self.a)
        low = wavfile.read(self.out / 'low.wav')[1]
        np.testing.assert_allclose(low, self.a / 2, atol=2e-6)
        report = json.loads((self.out / 'report.json').read_text())
        self.assertGreater(report['ambiguous_energy_fraction'], .99)

    def test_one_sample_and_zero_mix(self):
        self.train()
        self.split(np.zeros(1))
        self.assertEqual(wavfile.read(self.out / 'high.wav')[1].tolist(), [0.0])

    def test_reject_rate_and_stereo_without_partial_results(self):
        self.train()
        for rate, data, reason in [(16000, self.a, 'rate'), (8000, np.c_[self.a,self.a], 'mono')]:
            wavfile.write(self.mix, rate, data)
            result = command('separate', self.model, self.mix, self.out)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(reason, result.stderr.lower())
            self.assertFalse(self.out.exists())

    def test_reject_silent_training(self):
        wavfile.write(self.p / 'train/high/solo.wav', self.rate, self.a * 0)
        result = command('train', self.p / 'train', self.model)
        self.assertIn('silent', result.stderr.lower())
        self.assertFalse(self.model.exists())

    def test_keep_existing_output(self):
        self.train()
        wavfile.write(self.mix, self.rate, self.a)
        self.out.mkdir()
        old = self.out / 'low.wav'
        old.write_bytes(b'original')
        self.assertNotEqual(command('separate',self.model,self.mix,self.out).returncode, 0)
        self.assertEqual(old.read_bytes(), b'original')


if __name__ == '__main__':
    unittest.main()
