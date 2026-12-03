import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from bragg import angles_for_span, compare, disturbances, peaks
from experiment import HERE, assess, load_config, run


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config(HERE / 'settings.json')

    def test_raw_width_pairing_and_standard_bias(self):
        noise = disturbances(3, 2)
        def spectrum(span, bias):
            return peaks(self.config, angles_for_span(span), 400, bias, noise)
        narrow, wide, shifted = spectrum(20, 0), spectrum(100, 0), spectrum(100, .45)
        for lo, hi, changed in zip(narrow, wide, shifted):
            self.assertAlmostEqual(lo['sample_rad'] - lo['intrinsic_rad'] - lo['instrument_rad'],
                                   hi['sample_rad'] - hi['intrinsic_rad'] - hi['instrument_rad'])
            self.assertAlmostEqual(lo['standard_rad'] - lo['instrument_rad'],
                                   hi['standard_rad'] - hi['instrument_rad'])
            self.assertAlmostEqual(changed['corrected_rad'] - hi['corrected_rad'], -.00045)
        self.assertEqual(compare(wide, self.config)['uncorrected'],
                         compare(shifted, self.config)['uncorrected'])

    def test_noiseless_limits(self):
        for span in (20, 100):
            for strain in (0, 400, 1200):
                rows = peaks(self.config, angles_for_span(span), strain, 0, [(0, 0)] * 6)
                fit = compare(rows, self.config)['corrected']
                self.assertEqual(fit.reason, 'ok')
                self.assertAlmostEqual(fit.size_nm, 80)
                self.assertAlmostEqual(fit.strain_ue, strain)

    def test_streaming_study_can_be_replayed(self):
        cfg = dict(self.config, trials=3, spans_deg=[20, 100], strain_ue=[400], bias_mrad=[0, 1.5])
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            decisions = run(cfg, target)
            self.assertEqual(len(decisions), 2)
            with gzip.open(target / 'trials.csv.gz', 'rt') as f:
                records = list(csv.DictReader(f))
            self.assertEqual(len(records), 36)
            for row in records:
                rows = peaks(cfg, angles_for_span(float(row['span_deg'])), 400,
                             float(row['bias_mrad']), disturbances(cfg['seed'], int(row['trial'])))
                fit = compare(rows, cfg)[row['method']]
                self.assertEqual(row['reason'], fit.reason)
                if fit.size_nm is not None:
                    self.assertEqual(float(row['size_nm']), fit.size_nm)

    def test_config_rejects_negative_noise_and_nonfinite_input(self):
        for key, value in [('sample_noise_mrad', -1), ('bias_mrad', [float('nan')]), ('trials', 0)]:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / 'config.json'
                p.write_text(json.dumps(dict(self.config, **{key: value})))
                with self.assertRaises(ValueError):
                    load_config(p)

    def test_decision_boundaries(self):
        baseline = dict(d_med_nm=10, e_med_ue=10, invalid_fraction=.01)
        wide = dict(d_med_nm=8, e_med_ue=8, invalid_fraction=.03)
        self.assertEqual(assess(baseline, wide), 'supported')
        self.assertEqual(assess(baseline, dict(wide, e_med_ue=8.001)), 'not_supported')
        self.assertEqual(assess(baseline, dict(wide, invalid_fraction=.031)), 'not_supported')
        self.assertEqual(assess(baseline, dict(wide, e_med_ue=None)), 'no_valid_pair')
