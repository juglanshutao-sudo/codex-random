import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from queue_model import SCALE, generate, load_jobs, simulate

HERE = Path(__file__).parent


class Recheck(unittest.TestCase):
    def test_states_from_all_prior_intervals(self):
        for seed in (10, 19):
            jobs = generate(6, .87, 5, 16*SCALE, seed)
            for p in (1, 2*SCALE, 4*SCALE):
                rows, _, _ = simulate(jobs, 6, 'stale', p)
                history = []
                for j, row in zip(jobs, rows):
                    snap = j.arrival // p * p
                    observed = [sum(server == candidate and a < snap < end
                                    for server, a, end in history) for candidate in (j.a, j.b)]
                    actual = [sum(server == candidate and j.arrival < end
                                  for server, _, end in history) for candidate in (j.a, j.b)]
                    self.assertEqual(observed, [row.seen_a, row.seen_b])
                    self.assertEqual(actual, [row.true_a, row.true_b])
                    history.append((row.server, j.arrival, row.finish))

    def test_malformed_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'bad.csv'
            for record, message in [('0,1,1,1,0', 'distinct'), ('0,-2,1,0,0', 'positive'),
                                    ('1,1,1,0,0\n0,2,1,0,1', 'sorted'),
                                    ('NaN,1,1,0,1', 'range'), ('0,1,0,1,3', 'tie')]:
                path.write_text('arrival,service,a,b,tie\n' + record + '\n')
                with self.assertRaisesRegex(ValueError, message):
                    load_jobs(path, 2)

    def test_cli_replay_generated_sample(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            data = base / 'trial.csv'
            out = base / 'ledger'
            for command in (['sample', '--out', str(data)], ['replay', str(data), '--servers', '12',
                                                              '--period', '2', '--out', str(out)]):
                subprocess.run([sys.executable, '-B', str(HERE / 'lab.py'), *command],
                               capture_output=True, text=True, check=True)
            with (out / 'stale.csv').open() as stream:
                traces = list(csv.DictReader(stream))
            jobs = generate(12, .8, 8, 8*SCALE, 6300)
            self.assertEqual(load_jobs(data, 12), jobs)
            self.assertEqual(len(traces), len(jobs))
            self.assertTrue(all(float(r['age']) < 2 for r in traces))
