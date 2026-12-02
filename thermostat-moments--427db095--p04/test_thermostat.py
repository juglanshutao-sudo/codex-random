import contextlib
import io
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import thermostat as th


class EquilibriumTests(unittest.TestCase):
    def run_case(self, scheme='BAOAB', **overrides):
        kwargs = dict(mass=1., k=1., thermal=1., gamma=1., h=.5, seed=7,
                      chains=4, burn=20, steps=400)
        return th.study(scheme, **(kwargs | overrides))

    def test_one_step_and_noise_in_physical_units(self):
        mass, k, thermal, h, gamma = 2.3, 8.2, .7, .22, .8
        scales = np.sqrt([thermal/k, mass*thermal])
        for scheme in th.SCHEMES:
            A, b = th.linear_step(scheme, h*math.sqrt(k/mass), gamma*h)
            decay = math.exp(-gamma*h)
            for q, p, z in [(1.2, -.8, 1.3), (0., 0., 1.), (1., 0., 0.)]:
                by_formula = scales*(A @ ([q, p]/scales) + b*z)
                physical = th.physical_step(scheme, q, p, z, h, mass, k, decay,
                                            math.sqrt(mass*thermal*(1-decay**2)))
                np.testing.assert_allclose(physical, by_formula, atol=1e-14)

    def test_closed_form_and_friction(self):
        for scheme in th.SCHEMES:
            for gamma in (.23, 3.4):
                case = self.run_case(scheme, mass=2., k=3., thermal=7., h=1.1, gamma=gamma)
                d = 1 - 1.1**2 * 3 / 8
                expected = np.diag([7/3, 14*(d if scheme=='BAOAB' else 1/d)])
                np.testing.assert_allclose(case['discrete_cov'], expected, atol=1e-10)
                self.assertLess(case['normalized_lyapunov_residual'], 1e-11)

    def test_small_step_limit_and_boundaries(self):
        for scheme in th.SCHEMES:
            case = self.run_case(scheme, h=.001)
            np.testing.assert_allclose(case['ratio_prediction'], [1, 1], atol=3e-7)
            for h, status in [(2., 'boundary'), (2.01, 'unstable'), (1e-16, 'unresolved_precision')]:
                case = self.run_case(scheme, h=h)
                self.assertEqual(case['status'], status)
                self.assertNotIn('discrete_cov', case)

    def test_thermalization_and_independent_chains(self):
        case = self.run_case(burn=0)
        self.assertFalse(case['burn_adequate_1pct'])
        self.assertAlmostEqual(case['burn_max_fractional_cov_deficit'], 1)
        self.assertEqual(case['resolves_bias_q_p'], [False, False])
        chain_q = [v[0] for v in case['chain_moments_q2_p2_qp']]
        self.assertEqual(len(set(chain_q)), len(chain_q))
        self.assertTrue(self.run_case(burn=200)['burn_adequate_1pct'])

    def test_invalid(self):
        for kwargs in [dict(mass=0), dict(thermal=math.inf), dict(h=-1),
                       dict(chains=1), dict(seed=-3), dict(burn=-1), dict(steps=0)]:
            with self.assertRaises(ValueError):
                self.run_case(**kwargs)

    def test_cli_and_permutation(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'scan.json'
            def cli(dts):
                args = ['thermostat.py', '--out', str(output), '--dt', dts, '--chains', '4',
                        '--steps', '100', '--burn', '10', '--scheme', 'ABOBA']
                with patch.object(sys, 'argv', args), contextlib.redirect_stdout(io.StringIO()):
                    th.main()
                return json.loads(output.read_text())['cases']
            self.assertEqual(cli('.5,2'), list(reversed(cli('2,.5'))))


if __name__ == '__main__':
    unittest.main()
