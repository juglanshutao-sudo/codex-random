import unittest
from datetime import datetime, timedelta
from pathlib import Path

import degree_slice as ds


class FiveMinuteTests(unittest.TestCase):
    def test_end_stamps_and_magnitude(self):
        midnight = datetime(2024,5,1)
        bins = {midnight + timedelta(minutes=5*i): 20.0 for i in range(1,289)}
        bins[midnight] = -30  # end of the previous local day
        bins[midnight + ds.DAY] = 10
        row = {"date":"2024-05-01","hourly":18.0}
        summary = {"lower":10.0,"upper":20.0,"input_unit":"C","degree_day_unit":"F"}
        ds.compare_fine([row],summary,bins)
        self.assertAlmostEqual(row["five_minute"],287*18/288)
        self.assertEqual(row["five_minute_bins"],288)
        self.assertEqual(summary["five_minute_comparison"]["paired_days"],1)
        del bins[midnight + timedelta(minutes=5)]
        ds.compare_fine([row],summary,bins)
        self.assertIsNone(row["five_minute"])
        self.assertIsNone(summary["five_minute_comparison"]["cumulative_difference"])

    def test_reopen_archive_with_integer_tenths_oracle(self):
        import csv
        from collections import defaultdict
        import json
        from decimal import Decimal
        with open("examples/subhourly.csv") as source:
            by_day = defaultdict(list)
            for r in csv.DictReader(source):
                d = (datetime.fromisoformat(r["time"])-timedelta(minutes=1)).date()
                if r["temp"]:
                    by_day[d].append(min(100,max(0,int(Decimal(r["temp"])*10)-100)))
        known = [sum(v) for v in by_day.values() if len(v)==288]
        with open("evidence/fine-summary.json") as source:
            archived = json.load(source)["five_minute_comparison"]
        self.assertEqual(len(known),13)
        self.assertAlmostEqual(archived["five_minute_sum"],sum(known)/2880)
        self.assertEqual(archived["largest_absolute_difference_date"],"2024-05-02")
        self.assertEqual(len(ds.read_csv(Path("examples/subhourly.csv"),True,5)),4032)
