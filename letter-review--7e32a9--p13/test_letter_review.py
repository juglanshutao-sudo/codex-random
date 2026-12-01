import math
import unittest

from letter_review import evaluate, fit, make_splits, normalize, predict

class LetterReviewTests(unittest.TestCase):
    def test_grouping(self):
        rows = [('spam', 'WIN 123!'), ('spam', 'win 789'), ('ham', 'meeting today'),
                ('ham', 'see you'), ('ham', 'SEE you.'), ('spam', 'bonus prize'),
                ('ham', 'train delayed'), ('spam', 'free gift'), ('ham', 'free gift')]
        splits, counts = make_splits(rows, 'test')
        keys = [{normalize(msg) for _, msg in split} for split in splits]
        self.assertEqual(counts['conflicting_groups'], 1)
        self.assertEqual(counts['retained_groups'], 5)
        self.assertEqual(sum(map(len, keys)), len(set.union(*keys)))
        self.assertNotIn(normalize('free gift'), set.union(*keys))

    def test_attribution_reconstructs_log_odds(self):
        model = fit([('spam', 'prize bonus'), ('spam', 'prize offer'),
                     ('ham', 'train meeting'), ('ham', 'meet today')])
        result = predict(model, 'prize prize train unknown')
        self.assertAlmostEqual(result['prior_log_odds'] + sum(x['log_odds'] for x in result['contributions']), result['raw_log_odds'])
        self.assertGreater(result['contributions'][0]['log_odds'], 0)
        self.assertEqual(result['unseen_count'], 1)
        self.assertAlmostEqual(result['raw_probability'], 1 / (1 + math.exp(-result['raw_log_odds'])))

    def test_evaluation_contains_only_aggregates(self):
        rows = []
        for i in range(26):
            rows.extend([('spam', 'Offer '+chr(97+i)), ('ham', 'Private '+chr(97+i))])
        result, _, _ = evaluate(rows, 'test')
        self.assertEqual(sum(result['splits']), 52)
        self.assertNotIn('Private', str(result))
        self.assertEqual(sum(item['count'] for item in result['calibrated']['bins']), result['splits'][2])

    def test_calibration_transform_is_identical_at_large_raw_score(self):
        model = fit([('spam', 'prize prize'), ('ham', 'meeting today')])
        result = predict(model, 'prize ' * 200, (0.01, 0))
        self.assertGreater(result['raw_log_odds'], 60)
        self.assertAlmostEqual(result['calibrated_probability'], 1/(1+math.exp(-0.6)))

    def test_extreme_wrong_logits_and_bom(self):
        from letter_review import metrics, parse_rows, sigmoid

        self.assertEqual(parse_rows('\ufeffham\thello'), [('ham', 'hello')])
        scores = [(sigmoid(80), 0, 80), (sigmoid(-80), 1, -80)]
        self.assertAlmostEqual(metrics(scores)['log_loss'], 80)
        model = fit([('spam', 'prize prize'), ('ham', 'meeting today')])
        out = predict(model, 'prize ' * 200, (2., 0.))
        self.assertEqual(out['calibrated_log_odds'], 120.)
        self.assertAlmostEqual(metrics([(out['calibrated_probability'], 0,
                                         out['calibrated_log_odds'])])['log_loss'], 120.)
