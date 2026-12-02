import tempfile
import unittest
from pathlib import Path
from xml.etree.ElementTree import parse

from firn import Year, read_history, sample, simulate
from plot_core import render


class EndBoundary(unittest.TestCase):
    def test_budget_endpoint_is_sampleable(self):
        rows = read_history(Path(__file__).resolve().parents[1] / 'examples/drift-ridge.csv')
        budgets, layers = simulate(rows)
        full = sample(layers, 0., budgets[-1].end_depth_m)
        self.assertEqual(budgets[-1].end_depth_m, layers[-1].base_m)
        self.assertAlmostEqual(sum(part.mass_kg_m2 for part in full), budgets[-1].column_mass_kg_m2)

    def test_surface_middle_and_base_hiatuses_render(self):
        rows = [Year(2000+i, a, 400, .05) for i, a in enumerate([0, .2, 0, .3, 0])]
        _, layers = simulate(rows)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'profile.svg'
            render(path, rows, layers)
            gap_ids = {e.get('id') for e in parse(path).iter() if (e.get('id') or '').startswith('hiatus-')}
            self.assertEqual(gap_ids, {'hiatus-0-1', 'hiatus-2-3', 'hiatus-4-5'})
