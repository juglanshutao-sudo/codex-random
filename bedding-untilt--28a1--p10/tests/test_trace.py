import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from trace_stations import MEMBERS, RAW, SUMMARY, traces


class EvidenceTrace(unittest.TestCase):
    def test_all_site_members_and_ranked_anomalies(self):
        rows, details = traces(RAW)
        points = {r['site']:r for r in (dict(zip(SUMMARY,row)) for row in rows)}
        members = [dict(zip(MEMBERS,row)) for row in details]
        self.assertEqual(len(members),42)
        self.assertEqual(sum(r['different_directions'] for r in points.values()), 13)
        for site, count, first, best_omit in [('jm009',5,'jm009h','jm009h'),('jm021',8,'jm021e','jm021a')]:
            with self.subTest(site=site):
                note = points[site]
                self.assertLess(note['specimen_gap_deg'], .05)
                self.assertEqual(note['different_directions'],count)
                self.assertEqual(note['best_omit_sample'],best_omit)
                group = [r for r in members if r['site']==site]
                self.assertEqual(group[0]['sample'],first)
                self.assertEqual(list(range(1,9)),[r['rank'] for r in group])
                self.assertTrue(all(r['sample_I']==r['specimen_I'] for r in group))
        self.assertGreater(points['jm009']['gap_after_yaw_deg'],1.5)
        self.assertLess(points['jm021']['gap_after_yaw_deg'],.05)
