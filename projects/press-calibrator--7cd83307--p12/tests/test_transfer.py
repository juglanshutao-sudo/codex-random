import unittest
from statistics import fmean
from tint import observations
from tones import check_rows
from transfer import DATA, compare


class TransferStudy(unittest.TestCase):
    def test_outer_folds_and_residuals(self):
        rows = check_rows(observations(DATA/'fogra-train.csv') + observations(DATA/'fogra-holdout.csv'))
        folds, patches = compare(rows)
        self.assertEqual(len(folds),5)
        self.assertEqual(len({(p['held_out'],p['patch']) for p in patches}),137)
        for r in folds:
            self.assertEqual(len(r['training_groups'].split()),4)
            self.assertNotIn(r['held_out'],r['training_groups'].split())
            held = [p for p in patches if p['held_out']==r['held_out']]
            self.assertEqual(len(held),r['patches'])
            self.assertAlmostEqual(r['learned_mae'],fmean(abs(p['learned_lstar']-p['lstar']) for p in held))
            self.assertEqual(r['reachable']+r['unreachable'],len(held))
        # Changing every label of the outer test condition must leave its fitted
        # complexity and every predicted L* unchanged.
        altered = [{**r,'lstar':50} if r['group']=='FOGRA39L' else r for r in rows]
        changed, changed_patches = compare(altered)
        old_fold = next(r for r in folds if r['held_out']=='FOGRA39L')
        new_fold = next(r for r in changed if r['held_out']=='FOGRA39L')
        self.assertEqual(old_fold['selected_limit'],new_fold['selected_limit'])
        self.assertEqual([p['learned_lstar'] for p in patches if p['held_out']=='FOGRA39L'],
                         [p['learned_lstar'] for p in changed_patches if p['held_out']=='FOGRA39L'])
