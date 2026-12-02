"""The adaptive frame grid must preserve authored stops within a stated budget."""
from pathlib import Path
import tempfile
import unittest

import numpy as np
import table_reed as tr


class BakeGrid(unittest.TestCase):
    def setUp(self):
        self.recipe = Path(__file__).parent/"examples/key-stop.json"
        self.positions,self.coeffs = tr.recipe_coeffs(tr.load(self.recipe))
        self.waves = tr.cycles(self.coeffs)

    def test_automatic_grid_saves_missing_accent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"bank"
            tr.build(self.recipe,path)
            info, samples = tr.open_bank(path)
            self.assertEqual((info["count"],info["fit"]["max_rms"]),(9,0))
            self.assertTrue(info["fit"]["within_target"])
            self.assertLess(np.max(abs(samples[3]-self.waves[2])),.501/tr.PCM)

    def test_budget_exhaustion_selects_lowest_error(self):
        # The best budget is sometimes an intermediate, not the largest allowed.
        candidates = []
        for n in range(5,9):
            grid = np.arange(n)/(n-1)
            probe = np.linspace(0,1,1601)
            def interp(x,xp,y):
                return np.stack([np.interp(x,xp,row) for row in y.T],axis=1)
            ref = interp(probe,self.positions,self.waves)
            sampled = interp(grid,self.positions,self.waves)
            rms = np.sqrt(np.mean((ref-interp(probe,grid,sampled))**2,axis=1)).max()
            candidates.append((rms,n))
            error,_ = tr.key_error(self.positions,self.waves,n)
            self.assertAlmostEqual(error,rms,places=12)
        count,fit=tr.choose_grid(self.positions,self.waves,None,8,-100)
        best_error,best_count=min(candidates)
        self.assertEqual(count,best_count)
        self.assertAlmostEqual(fit["max_rms"],best_error,places=12)
        self.assertFalse(fit["within_target"])

    def test_explicit_count_unchanged_and_tampered_fit_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            bank=Path(directory)/"bank"
            tr.build(self.recipe,bank,5)
            info,_=tr.open_bank(bank)
            self.assertGreater(info["fit"]["max_rms"],0.25)
            self.assertEqual(info["fit"]["worst_key"],2)
            info["fit"]["max_rms"]=0
            tr.dump(bank/"manifest.json",info)
            with self.assertRaisesRegex(ValueError,"fit disagrees"):
                tr.open_bank(bank)

    def test_original_v1_bank_reopens(self):
        info,data=tr.open_bank(Path(__file__).parent/"examples/estuary-bank")
        self.assertNotIn("fit",info)
        self.assertEqual(data.shape,(17,1024))
