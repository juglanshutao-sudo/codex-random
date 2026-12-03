import csv
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from roadiri import analyze


class Events(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.cfg = dict(distance_unit='m', elevation_unit='m', sample_step_m=0.25,
                        segment_edges_m=[0,70], window_m=4, window_step_m=0.25)

    def run_job(self, cfg, rows):
        profile, job = self.path/'road.csv', self.path/'job.json'
        with profile.open('w') as stream:
            w = csv.writer(stream)
            w.writerow(['distance','left','right'])
            w.writerows(rows)
        job.write_text(json.dumps(cfg))
        return analyze(job, [profile])[0]

    def repeated(self):
        return [(25*j+0.25*i, round(0.003*math.sin(0.41*i),10),
                 round(0.003*math.sin(0.41*i),10)) for j in range(3) for i in range(81)]

    def test_repeated_peak_first_chainage(self):
        r = self.run_job(self.cfg, self.repeated())
        for side in ('left','right','paired'):
            self.assertEqual(r['short_windows'][side]['peak']['from_m'], 0.5)

    def test_filter_support_distinct_from_initialization(self):
        cfg = {**self.cfg, 'sample_step_m':0.05, 'segment_edges_m':[0,0.1], 'init_m':0.075}
        r = self.run_job(cfg,[(0,0,0),(0.05,0.001,0.001),(0.1,0.002,0.002)])
        self.assertEqual([s['reason'] for s in r['unavailable']], ['filter_tail']*2)
        self.assertEqual([s['initialization'] for s in r['runs']], ['applied']*2)
        self.assertIsNone(r['overall']['left']['iri_m_per_km'])


    def test_events_cross_labels_and_stop_at_data_gaps(self):
        cfg = {**self.cfg, 'event_threshold_m_per_km':0.001,
               'segment_edges_m':[0,8,40,70], 'stations':[
                   {'at_m':0, 'station_m':1000, 'direction':1, 'branch':'A'},
                   {'at_m':9, 'station_m':901, 'direction':-1, 'branch':'B'}]}
        rows = self.repeated()
        result = self.run_job(cfg, rows)
        changed = self.run_job({**cfg, 'segment_edges_m':[0,70], 'stations':[]}, rows)
        for side in ('left','right','paired'):
            events = result['short_windows'][side]['events']
            plain = changed['short_windows'][side]['events']
            self.assertEqual([(e['from_m'], e['to_m']) for e in events],
                             [(0,20),(25,45),(50,70)])
            self.assertEqual([e['peak']['from_m'] for e in events],
                             [e['peak']['from_m'] for e in plain])
            self.assertEqual([e['window_count'] for e in events], [65]*3)
            self.assertEqual([s['section'] for s in events[0]['section_overlaps']], [1,2])
            self.assertEqual([s['branch'] for s in events[0]['station_spans']], ['A','B'])
            self.assertEqual(events[0]['raw_bracket'], ['F1:2','F1:82'])

    def test_tiny_exclusion_splits_events(self):
        cfg = {**self.cfg,'event_threshold_m_per_km':0.001,
               'exclusions_m':[[8.0,8.0+1e-10]]}
        events = self.run_job(cfg, self.repeated())['short_windows']['paired']['events']
        self.assertEqual([(e['from_m'],e['to_m']) for e in events[:2]], [(0,8),(8.25,20)])

    def test_decimal_touch_and_disabled_or_empty_results(self):
        rows = self.repeated()[:81]
        cfg = {**self.cfg,'segment_edges_m':[0,20],'window_m':0.1,'window_step_m':0.1}
        enabled = {**cfg,'event_threshold_m_per_km':1e-7}
        e = self.run_job(enabled, rows)['short_windows']['paired']['events']
        self.assertEqual([(v['from_m'], v['to_m']) for v in e], [(0,20)])
        disabled = self.run_job(cfg, rows)['short_windows']['paired']
        self.assertNotIn('events', disabled)
        empty = self.run_job({**cfg,'event_threshold_m_per_km':1000}, rows)
        self.assertEqual(empty['short_windows']['paired']['events'], [])
        with self.assertRaisesRegex(ValueError, 'event_threshold'):
            self.run_job({**cfg,'event_threshold_m_per_km':-4}, rows)

    def test_decimal_exclusion_endpoints(self):
        rows = self.repeated()[:81]
        for width, step, exclusion, total, expected, first_end in (
                (7.62, 0.25, [8.12,8.20], 50, 20, 8.12),
                (0.1, 0.1, [0.3,0.4], 200, 199, 0.3)):
            with self.subTest(width=width):
                cfg = {**self.cfg, 'segment_edges_m':[0,20], 'window_m':width,
                       'window_step_m':step, 'exclusions_m':[exclusion],
                       'event_threshold_m_per_km':1e-7}
                result = self.run_job(cfg, rows)['short_windows']
                self.assertEqual(result['grid_starts'], total)
                for side in ('left','right','paired'):
                    self.assertEqual(result[side]['complete_windows'], expected)
                    self.assertEqual(result[side]['qualifying_windows'], expected)
                    self.assertEqual(result[side]['events'][0]['to_m'], first_end)

    def test_decimal_cut_inside_window_is_real_even_one_ulp(self):
        rows = self.repeated()[:81]
        for cutoff in (8.12 - 1e-10, math.nextafter(8.12, -math.inf)):
            cfg = {**self.cfg, 'segment_edges_m':[0,20], 'window_m':7.62,
                   'window_step_m':0.25, 'exclusions_m':[[cutoff,8.20]],
                   'event_threshold_m_per_km':1e-7}
            field = self.run_job(cfg, rows)['short_windows']['paired']
            self.assertEqual(field['complete_windows'], 19)
            self.assertEqual(field['events'][0]['to_m'], 7.87)

    def test_no_partial_tail_window(self):
        rows = self.repeated()[:81]
        cfg = {**self.cfg, 'segment_edges_m':[0.25,19.949999999999],
               'window_m':0.1, 'window_step_m':0.1}
        short = self.run_job(cfg, rows)['short_windows']
        self.assertEqual(short['grid_starts'], 196)
