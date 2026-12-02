import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import clocktrail as ct
from experiments.score_ashland import score

HERE = Path(__file__).resolve().parent
FIELD = HERE/'samples'/'ashland'


class HeldOutChecks(unittest.TestCase):
    def setUp(self):
        self.models = ct.clocks((FIELD/'anchors.csv').read_bytes())
        self.header = 'check_id,camera,session,local,utc,bound_s\n'

    def test_limits_and_duplicate_times(self):
        base = 'a,demo,lap,2002-04-21T10:37:03,2002-04-21T14:37:01.200000Z,0.05\n'
        def assess(body):
            return ct.assess_checks((self.header+body).encode(), self.models,21600,100)
        checks, blocked = assess(base)
        self.assertEqual(checks[0]['state'],'consistent')
        self.assertFalse(blocked)
        self.assertEqual(assess(base.replace('200000Z','200001Z'))[0][0]['state'],'contradicted')
        self.assertEqual(assess(base.replace('10:37:03','10:30:00'))[0][0]['state'],'outside_clock_support')
        self.assertEqual(assess(base.replace(',lap,',',reset,'))[0][0]['state'],'no_clock')
        for invalid in [base.replace('10:37:03','10:38:08'),base+base,base+base.replace('a,demo','b,demo')]:
            with self.assertRaises(ValueError):
                assess(invalid)

    def test_end_to_end_interval_quarantine_and_measured_holdout(self):
        with tempfile.TemporaryDirectory() as tmp:
            for checkfile, count in [('checks',8),('checks-contradiction',4)]:
                out = Path(tmp)/checkfile
                cmd = [sys.executable,'-B',HERE/'clocktrail.py','--photos',FIELD/'photos.csv',
                       '--gpx',FIELD/'support.gpx','--anchors',FIELD/'anchors.csv','--clock-checks',
                       FIELD/(checkfile+'.csv'),'--out',out]
                result = subprocess.run(cmd,capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                report = json.loads((out/'quality.json').read_bytes())
                self.assertEqual(report['located'],count)
                self.assertEqual(len(report['clock_checks']),2)
                with (out/'review.csv').open() as stream:
                    rows = list(csv.DictReader(stream))
                if count == 8:
                    measured = score(FIELD,out)
                    self.assertEqual(measured['n'],count)
                    self.assertGreater(measured['max_error_m'],15)
                    self.assertLess(measured['median_error_m'],measured['previous_fix_median_error_m'])
                else:
                    self.assertEqual(report['clock_checks'][1]['residual_s'],-3.1)
                    self.assertTrue(all(r['status']=='located' for r in rows[:4]))
                    for row in rows[4:]:
                        self.assertEqual(row['failed_checks'],'["check-second"]')
                        self.assertEqual((row['status'],row['longitude']),('clock_contradicted',''))

    def test_single_anchor_quarantine_excludes_measured_anchor(self):
        models = ct.clocks((HERE/'samples'/'anchors.csv').read_bytes())
        data = self.header+'solo,shore,am,2025-07-10T09:03:21,2025-07-10T00:03:25Z,0\n'
        checks, blocked = ct.assess_checks(data.encode(),models,21600,100)
        self.assertEqual(checks[0]['state'],'contradicted')
        key = ('shore','am')
        r = dict(camera='shore',session='am',file='x',local='2025-07-10T09:03:22')
        self.assertEqual(ct.correlate(r,models[key],[],21600,100,blocked)['status'],'clock_contradicted')
        r['local'] = '2025-07-10T09:03:01'
        self.assertEqual(ct.correlate(r,models[key],[],21600,100,blocked)['status'],'no_track_support')
