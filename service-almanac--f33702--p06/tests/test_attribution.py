import csv
import io
import unittest

from test_workflow import CAIRNS, run


class AttributionAudit(unittest.TestCase):
    def test_counterfactual_calendar_without_exceptions(self):
        report=run(CAIRNS,'2026-12-04','2026-12-25','--format','drivers')
        self.assertEqual(report.returncode,0,report.stderr)
        rows=list(csv.DictReader(io.StringIO(report.stdout)))
        holiday=[row for row in rows if row['service_day']=='2026-12-25']
        self.assertEqual(sum(int(row['weekly_scheduled']) for row in holiday),1442)
        self.assertEqual(sum(int(row['effective_scheduled']) for row in holiday),429)
        self.assertEqual(sum(int(row['override_delta_low']) for row in holiday),-1013)
        self.assertEqual({row['decision'] for row in holiday},{'added','removed'})

    def test_night_origin_destination_even_if_other_date_not_compared(self):
        report=run(CAIRNS,'2026-12-04','2026-12-25','--route','110N-33','--format','ledger')
        self.assertEqual(report.returncode,0,report.stderr)
        rows=list(csv.DictReader(io.StringIO(report.stdout)))
        night=next(r for r in rows if r['carry_out_low']=='1')
        self.assertTrue(night['local_first'].startswith('2026-12-05T00:'))
        self.assertEqual(night['local_last'],night['local_first'])
        self.assertTrue(night['local_first'].endswith('+10:00'))

    def test_civil_date_that_reappears_after_midnight(self):
        from datetime import date, datetime, timedelta, timezone
        from zoneinfo import ZoneInfo
        from semantics import civil_ranges
        zone=ZoneInfo('America/St_Johns')
        target=date(2006,10,29)
        spans=civil_ranges(target,target,zone)
        self.assertEqual(len(spans),2)
        anchor=datetime(2006,10,29,12,tzinfo=zone).astimezone(timezone.utc)-timedelta(hours=12)
        for seconds in range(-7200,91000,19):
            expected=(anchor+timedelta(seconds=seconds)).astimezone(zone).date()==target
            self.assertEqual(any(lo<=seconds<hi for lo,hi in spans),expected)

    def test_skipped_civil_date(self):
        from datetime import date
        from zoneinfo import ZoneInfo
        from semantics import civil_ranges
        day=date(2011,12,30)
        self.assertEqual(civil_ranges(day,day,ZoneInfo('Pacific/Apia')),())
