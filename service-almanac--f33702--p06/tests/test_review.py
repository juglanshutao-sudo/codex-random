import tempfile
import unittest
from pathlib import Path

from semantics import partition_count, Window
from test_workflow import fixture, run
import json


class ReviewRegressions(unittest.TestCase):
    def test_each_window_has_one_phase_across_all_subintervals(self):
        for h in (3, 5, 8):
            window = Window(7, 28, h, 'headway')
            for cuts in ((), ((0,6),(8,9),(10,12)), ((0,10),(15,20),(24,30))):
                labels = [[any(lo<=t<hi for lo,hi in cuts) for t in range(7+p,28,h)] for p in range(h)]
                inside = [sum(x) for x in labels]
                outside = [len(x)-sum(x) for x in labels]
                self.assertEqual(partition_count(window,cuts),
                                 ((min(inside),max(inside)),(min(outside),max(outside))))

    def test_uncertain_route_count_and_route_typo(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'range.zip'
            fixture(path,trips='route_id,service_id,trip_id\nR,x,t\n',
                    stop_times='trip_id,stop_sequence,departure_time\nt,1,0:00:00\n',
                    frequencies='trip_id,start_time,end_time,headway_secs,exact_times\nt,07:00:00,07:00:30,60,0\n')
            compare=(path,'2026-01-02','2026-01-03')
            report=run(*compare,'--format','json')
            self.assertEqual(report.returncode,0,report.stderr)
            self.assertEqual(json.loads(report.stdout)['days'][0]['service_routes_range'],[0,1])
            self.assertIn('0..1 → 0',run(*compare).stdout)
            error=run(*compare,'--route','')
            self.assertEqual(error.returncode,2)
            self.assertIn('unknown route_id',error.stderr)
