import csv
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from bragg import angles_for_span, compare, peaks
from diagnose import common_trials, critical_offsets
from experiment import HERE, assess, load_config, run
from verify_edges import examples


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config(HERE/'settings.json')

    def test_review_edges(self):
        observed = examples()
        self.assertEqual(observed['zero_noise'][2], 'at_numerical_floor')
        self.assertEqual(observed['nonpositive_sample_count'], 4)
        self.assertEqual(set(observed['statuses'].values()), {'nonpositive_observation'})

    def test_exact_model_under_ill_conditioning(self):
        for narrow in (1e-6, 1e-12, 1e-20):
            config = dict(self.cfg, sample_noise_mrad=0, standard_noise_mrad=0,
                          bias_mrad=[0], strain_ue=[400], trials=1,
                          spans_deg=[narrow, 100], narrow_deg=narrow, wide_deg=100)
            with TemporaryDirectory() as folder:
                result, = run(config, Path(folder))
            self.assertEqual(result[2], 'no_valid_pair' if narrow == 1e-20 else 'numerical_conditioning_only')

    def test_subresolution_disturbances(self):
        for noise, bias in ((1e-20, 0), (0, 1e-20), (1e-15, 0)):
            config = dict(self.cfg, sample_noise_mrad=noise, standard_noise_mrad=0,
                          bias_mrad=[bias], strain_ue=[400], trials=3,
                          spans_deg=[1e-12,100], narrow_deg=1e-12, wide_deg=100)
            with TemporaryDirectory() as folder:
                result, = run(config, Path(folder))
            self.assertNotEqual(result[2], 'supported')

    def test_only_used_inputs_invalidate_method(self):
        rows = peaks(self.cfg, angles_for_span(100), 400, 0, [(0,0)]*6)
        rows[-1]['standard_rad'] = -0.001
        self.assertEqual({k:v.reason for k,v in compare(rows, self.cfg).items()},
                         {'corrected':'nonpositive_observation', 'uncorrected':'ok', 'single':'ok'})
        rows[-1]['standard_rad'] = 0.004
        rows[-1]['corrected_rad'] = -0.001
        self.assertEqual(compare(rows, self.cfg)['corrected'].reason, 'nonpositive_width')

    def test_one_unresolvable_metric_prevents_ratio_claim(self):
        base = dict(d_med_nm=1e-10, e_med_ue=10, invalid_fraction=0)
        wide = dict(d_med_nm=0, e_med_ue=2, invalid_fraction=0)
        self.assertEqual(assess(base, wide), 'not_supported')

    def test_bias_pole_bracketing(self):
        rows = list(critical_offsets(self.cfg))
        self.assertEqual(len(rows), 12)
        for span, c0, c1, critical, factor, bias, predicted, measured, status in rows:
            self.assertAlmostEqual(predicted, measured, delta=3e-17)
            self.assertEqual(status, 'ok' if factor < 1 else 'nonpositive_intercept')
            if span in (20,100):
                self.assertAlmostEqual(critical, {20:1.422713271,100:1.496884237}[span], places=8)
        row, = critical_offsets(dict(self.cfg, spans_deg=[1e-20]))
        self.assertEqual(row[-1], 'degenerate_angles')

    def test_empty_common_set_does_not_impute_errors(self):
        cfg = dict(self.cfg, strain_ue=[400], bias_mrad=[0], trials=2)
        with TemporaryDirectory() as d:
            with gzip.open(Path(d)/'trials.csv.gz', 'wt', newline='') as f:
                w = csv.writer(f)
                w.writerow(['method','span_deg','strain_ue','bias_mrad','trial','reason',
                            'size_abs_nm','strain_abs_ue'])
                for span, valid in ((20,0),(100,1)):
                    for trial in (0,1):
                        w.writerow(['corrected',span,400,0,trial,
                                    'ok' if trial == valid else 'negative_strain',1,2])
            row, = common_trials(cfg, Path(d))
            self.assertEqual(row[2:7], [2,0,1,1,0])
            self.assertEqual(row[7:], [None]*6)
