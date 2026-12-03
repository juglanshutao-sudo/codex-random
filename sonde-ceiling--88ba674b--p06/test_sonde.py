"""Black-box checks through the public CLI using genuine and hand-built soundings."""
import json
from pathlib import Path
import random
import subprocess
from probe_v0 import enumerate_window
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / 'samples/corpus-christi-20260101-00.txt'


def packet(points):
    header = SAMPLE.read_text().splitlines()[0]
    rows = []
    for z, tenths, *marker in points:
        rows.append(f"2{marker[0] if marker else 0}     0  10000B{z:5d}A{tenths:5d}B-9999 -9999 -9999 -9999 ")
    return header[:32] + f'{len(rows):4d}' + header[36:] + '\n' + '\n'.join(rows) + '\n'


def run(path, *args):
    return subprocess.run([sys.executable, '-B', str(ROOT/'sonde.py'), str(path), *map(str,args)],
                          text=True, capture_output=True)


class SoundingTests(unittest.TestCase):
    def analyze(self, body, *args):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'profile.txt'
            path.write_text(body)
            result = run(path, '--format', 'jsonl', *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

    def test_hidden_cold_layer(self):
        result = self.analyze(packet([(5000,0),(5200,0),(5550,-40),(6000,-10),(7000,-20)]),
                              '--max-gap',1000,'--at',5000)
        probe = result['probe']
        self.assertEqual(probe['status'], 'rejected')
        self.assertEqual(probe['reason'], 'window_lapse')
        self.assertEqual(probe['witness']['height_m'],5550)
        self.assertAlmostEqual(probe['witness']['lapse_c_per_km'], 4 / 0.55, places=5)
        self.assertEqual(probe['witness']['rows'][0]['line'],4)
        self.assertEqual(probe['endpoint_lapse_c_per_km'],1)

    def test_inclusive_threshold_and_exact_endpoint(self):
        r=self.analyze(packet([(5000,0),(5500,-10),(6000,-20),(6500,-30),(7000,-40)]))
        self.assertEqual((r['status'],r['lowest_passing_m']),('first_confirmed',5000))
        r=self.analyze(packet([(5000,0),(5500,-10),(6000,-20),(6500,-30),(6999,-39)]),'--at',5000)
        self.assertEqual(r['probe']['reason'],'top_short')

    def test_local_rejection_precedes_unseen_top(self):
        r=self.analyze(packet([(5000,0),(5500,-40)]),'--at',5000)
        self.assertEqual((r['probe']['status'],r['probe']['reason']),('rejected','local_lapse'))

    def test_native_counterexample_after_gap(self):
        r = self.analyze(packet([(5000,-100),(5100,-100),(6500,-200),(7000,-190)]), '--at', 5000)
        self.assertEqual(r['probe']['status'], 'rejected')
        self.assertEqual(r['probe']['barrier']['kind'], 'gap')
        self.assertEqual(r['probe']['witness']['height_m'], 6500)
        self.assertAlmostEqual(r['probe']['witness']['lapse_c_per_km'], 20/3)

    def test_knots_include_reported_level_without_using_marker(self):
        body = SAMPLE.read_text()
        a = self.analyze(body, '--include-knots')
        b = self.analyze(body.replace('22  5212','20  5212'), '--include-knots')
        self.assertEqual(a['lowest_passing_m'], b['lowest_passing_m'])
        self.assertLessEqual(a['lowest_passing_m'], 14764)
        self.assertEqual(a['candidate_basis'], 'regular_grid_and_native_heights')

    def test_gap_hides_earlier_candidate(self):
        r=self.analyze(packet([(5000,0),(5500,0),(7000,0),(7500,0),(8000,0),(8500,0),(9000,0)]),
                       '--at',5000)
        self.assertEqual((r['status'],r['lowest_passing_m']),('earlier_unresolved',7000))
        self.assertEqual(r['probe']['reason'],'gap')
        self.assertEqual([x['line'] for x in r['probe']['barrier']['rows']],[3,4])

    def test_conflicting_duplicates_block_even_short_bridges(self):
        r=self.analyze(packet([(5000,0),(5500,0),(5500,1),(6000,0),(6500,0),(7000,0)]),'--at',5000)
        self.assertEqual(r['probe']['reason'],'conflicting_height')
        self.assertEqual([x['line'] for x in r['probe']['barrier']['rows']],[3,4])

    def test_missing_and_marked_rows(self):
        r=self.analyze(packet([(-8888,-10,2),(5000,-9999),(5000,-100),(5000,-100),(5500,-100),
                               (6000,-100),(6500,-100),(7000,-100,2)]))
        self.assertEqual(r['diagnostics']['identical_duplicate_rows'],1)
        self.assertEqual(r['diagnostics']['missing_values'],{'GPH_-8888':1,'TEMP_-9999':1})
        self.assertEqual([x['height_m'] for x in r['reported']], [None,7000])
        self.assertIsNone(r['delta_to_lowest_reported_m'])

    def test_sample_batch_zip_and_text_agree(self):
        plain=run(SAMPLE,'--format','jsonl','--at',14764)
        self.assertEqual(plain.returncode,0,plain.stderr)
        a=json.loads(plain.stdout)
        self.assertEqual((a['numlev'],a['station'],a['reported'][0]['height_m'],a['reported'][0]['line']),
                         (371,'USM00072251',14764,138))
        self.assertEqual(a['reported'][0]['zflag'],'B')
        with tempfile.TemporaryDirectory() as d:
            z=Path(d)/'input.zip'
            with zipfile.ZipFile(z,'w') as bundle:
                bundle.writestr('station.txt',SAMPLE.read_bytes()*2)
            zipped=run(z,'--format','jsonl','--at',14764)
            self.assertEqual(zipped.returncode,0,zipped.stderr)
            first,second=map(json.loads,zipped.stdout.splitlines())
            self.assertEqual(first,a)
            self.assertEqual(second['reported'][0]['line'],138+372)

    def test_grid_does_not_depend_on_original_mark(self):
        sample = SAMPLE.read_text()
        unmarked = sample.replace('22  5212','20  5212')
        for step, expected in ((50,14800),(200,14800),(250,15000)):
            r = self.analyze(unmarked,'--step',step,'--at',14764)
            self.assertEqual((r['lowest_passing_m'], r['reported'],r['probe']['status']),
                             (expected, [], 'passed'))
            self.assertIsNone(r['delta_to_lowest_reported_m'])

    def test_full_window_matches_independent_dense_oracle(self):
        generator = random.Random(72251)
        for _ in range(12):
            heights = [5000,*sorted(generator.sample(range(5001,7000),5)),7000]
            profile = [(h,generator.randrange(-5,6)) for h in heights]
            oracle = enumerate_window(profile)
            rows = [(h,10*t) for h,t in profile]
            probe = self.analyze(packet(rows),'--at',5000,'--max-gap',2000)['probe']
            self.assertEqual(probe['status']=='passed',oracle['accept'])
            self.assertAlmostEqual(probe['witness']['lapse_c_per_km'],oracle['max'],places=6)

    def test_search_ceiling_and_interpolated_exact_upper_edge(self):
        r=self.analyze(packet([(21900,0),(22200,0),(23001,-10),(24201,-30)]),
                       '--at',22000,'--max-gap',1200)
        self.assertEqual(r['lowest_passing_m'],22000)
        self.assertEqual(r['status'],'earlier_unresolved')
        self.assertEqual(r['probe']['witness']['height_m'],24000)
        self.assertEqual([v['line'] for v in r['probe']['witness']['rows']],[4,5])

    def test_export_all_layers_retains_qc_codes_and_multiple_station_marks(self):
        body=packet([(5000,-8888,2),(5400,-10,2),(5500,-10),(6000,-10)])
        r=self.analyze(body,'--levels')
        self.assertEqual(len(r['levels']),4)
        first=r['levels'][0]
        self.assertIsNone(first['temp_c'])
        self.assertEqual((first['raw'][22:27],first['zflag'],first['tflag']),('-8888','A','B'))
        self.assertEqual([v['height_m'] for v in r['reported']],[5000,5400])

    def test_no_usable_pairs_and_unmatched_filter(self):
        r=self.analyze(packet([(-9999,-10),(5000,-8888)]),'--trace')
        self.assertEqual(r['status'],'insufficient_coverage')
        self.assertEqual(r['first_unresolved']['reason'],'no_usable_pairs')
        self.assertEqual(len(r['trace']),86)
        self.assertNotEqual(run(SAMPLE,'--date','2026-01-02').returncode,0)
        self.assertNotEqual(run(SAMPLE,'--step',0).returncode,0)

    def test_reject_truncation_preserving_previous_output(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'bad.txt'; out=Path(d)/'output.jsonl'
            path.write_text(SAMPLE.read_text()+SAMPLE.read_text().splitlines()[0]+'\n')
            out.write_text('prior')
            proc=run(path,'--format','jsonl','--output',out)
            self.assertNotEqual(proc.returncode,0)
            self.assertIn('NUMLEV',proc.stderr)
            self.assertEqual(out.read_text(),'prior')


if __name__=='__main__':
    unittest.main()
