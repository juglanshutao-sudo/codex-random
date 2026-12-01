import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from decay import analyze, read_channel
from examples import response, write_wav


class Windows(unittest.TestCase):
    def test_geometric_energy_on_each_sample(self):
        rate, target = 8000, .6
        signal = list(response(rate=rate, rt60=target))
        fits, levels = analyze(signal, rate)
        q = 10 ** (-6/(rate*target))
        for i in (0, 1000, 3999, 8200):
            exact = -10 * math.log10(q**i * (1-q**(len(signal)-i)) / (1-q**len(signal)))
            self.assertAlmostEqual(levels[i], exact, places=9)
        for fit in fits['fits'].values():
            self.assertAlmostEqual(fit['seconds'], target, places=5)

    def test_short_and_noise(self):
        short = analyze(list(response(duration=.12)), 8000)[0]['fits']
        noisy = analyze(list(response(noise=.014)), 8000)[0]['fits']
        self.assertTrue(all('insufficient_observed_tail' in f['reasons'] for f in short.values()))
        self.assertTrue(noisy['EDT']['seconds'])
        self.assertIsNone(noisy['T30']['seconds'])
        self.assertIn('noise_margin_below_10_db', noisy['T30']['reasons'])

    def test_digital_padding_leaves_all_fits_unchanged(self):
        for params in ({'noise': .014}, {}, {'duration': .12}):
            signal = list(response(**params))
            raw, _ = analyze(signal, 8000)
            padded, _ = analyze(signal+[0.]*4000, 8000)
            self.assertEqual(raw['fits'], padded['fits'])
            self.assertEqual(raw['tail_mean_square_fs'], padded['tail_mean_square_fs'])
            self.assertEqual(padded['excluded_trailing_zero_frames'], 4000)

    def test_late_gain_fade_withholds_deep_fit(self):
        signal = [x * 10**(-2*min(1.,max(0., (i/8000-1.02)/.06)))
                  for i, x in enumerate(response(noise=.016))]
        report, _ = analyze(signal, 8000)
        self.assertGreater(report['preceding_mean_square_fs'],report['tail_mean_square_fs']*10)
        self.assertIn('noise_margin_below_10_db', report['fits']['T20']['reasons'])
        self.assertAlmostEqual(report['fits']['EDT']['seconds'], .6, delta=.01)

    def test_quantized_zeros_reported(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'quiet.wav'
            write_wav(p, [response(duration=1.4)], width=2)
            s, _ = read_channel(p, 1, 0)
            report, _ = analyze(s,8000)
            self.assertGreater(report['excluded_trailing_zero_frames'], 100)
            self.assertAlmostEqual(report['fits']['T20']['seconds'], .6, places=4)

    def test_zero_impulse_constant(self):
        for data in ([0.]*600, [1.] + [0.]*599, [.5]*600):
            self.assertTrue(all(f['seconds'] is None for f in analyze(data,8000)[0]['fits'].values()))

    def test_origin_channels_depth(self):
        with tempfile.TemporaryDirectory() as d:
            for width in (1,2,3,4):
                p = Path(d)/'stereo.wav'
                write_wav(p, [[.5, .25, -.5], [0., -.25, .75]], rate=8000, width=width)
                s, info = read_channel(p, 2, 1/8000)
                self.assertEqual(list(s), [-.25, .75])
                self.assertEqual(info['start_frame'], 1)
                with self.assertRaises(ValueError):
                    read_channel(p, 3, 0)

    def test_cli_csv(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            wav = work/'input.wav'
            write_wav(wav, [response()])
            proc = subprocess.run([sys.executable,'decay.py',str(wav),'--curve',str(work/'edc.csv')],
                                  check=True, text=True, capture_output=True)
            self.assertAlmostEqual(json.loads(proc.stdout)['fits']['T30']['seconds'], .6, places=4)
            rows = (work/'edc.csv').read_text().splitlines()
            self.assertEqual(len(rows), 9601)
            self.assertEqual(rows[0], 'source_frame,elapsed_s,edc_db')


if __name__ == '__main__':
    unittest.main()
