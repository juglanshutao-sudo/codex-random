import copy
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from spool_plan import Job, Spool, PlanError, match, solve, report

BASE = Path(__file__).resolve().parent


def s(key, usable, color='black'):
    return Spool(key, 'pla', color, 175, usable + 10, 10)


def j(key, weight, level=2, color='black'):
    return Job(key, 'pla', color, 175, weight, level)


class PlannerTests(unittest.TestCase):
    def test_greedy_trap(self):
        spools = [s('A', 800), s('B', 500)]
        jobs = [j('one', 500), j('two', 400), j('three', 400)]
        self.assertEqual(solve(spools, jobs)[0], (1, 0, 0))

    def test_reasons_and_reserves(self):
        spools = [s('A', 105), s('B', 20, 'white')]
        jobs = [j('high', 105, 1, '*'), j('low', 100, 3), j('huge', 300), j('red', 5, color='red')]
        data = report(spools, jobs)
        self.assertEqual([row['reason'] for row in data['unassigned']],
                         ['allocated_elsewhere', 'single_spool_capacity', 'no_compatible_spool'])
        self.assertEqual(data['spools'][0]['remaining_g'], '1.0')
        self.assertEqual(data['unassigned'][0]['shortfall_g'], '10.0')
        self.assertEqual(data['unassigned'][2]['new_spool_usable_g'], '0.5')

    def test_random_against_plain_enumeration(self):
        rng = random.Random(172)
        for _ in range(90):
            spools = [s(str(i), rng.randrange(0, 13), rng.choice(['black', 'white'])) for i in range(2)]
            jobs = [j(str(i), rng.randrange(1, 10), rng.randrange(1, 4), rng.choice(['black', 'white', '*'])) for i in range(4)]
            candidate, _ = solve(spools, jobs)
            scores = []
            for assignment in itertools.product((0, 1, None), repeat=len(jobs)):
                used = [0, 0]
                counts = [0, 0, 0]
                feasible = True
                for k, job in zip(assignment, jobs):
                    if k is None:
                        continue
                    if job.color not in ('*', spools[k].color):
                        feasible = False
                    used[k] += job.grams
                    counts[job.priority - 1] += 1
                if feasible and all(w <= sp.net - sp.reserve for w, sp in zip(used, spools)):
                    scores.append((tuple(counts) + (sum(used),), assignment))
            optimum = max(score for score, _ in scores)
            expected = next(a for score, a in scores if score == optimum)
            self.assertEqual(candidate, expected)

    def test_shape_limits_and_empty(self):
        self.assertEqual(report([], [])['assignments'], [])
        self.assertEqual(solve([], [j('a', 1)])[0], (None,))
        with self.assertRaises(PlanError):
            solve([s('one', 100)], [j(str(i), 1) for i in range(21)])
        with self.assertRaises(PlanError):
            solve([s('one', 100)], [j('a', 1)], state_limit=1)

    def test_cli_regeneration_and_bad_input(self):
        def run(a, b):
            return subprocess.run([sys.executable, '-B', BASE / 'spool_plan.py', a, b], capture_output=True)
        a, b = BASE / 'examples/spools.csv', BASE / 'examples/jobs.csv'
        result = run(a, b)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, run(a, b).stdout)
        self.assertEqual(len(json.loads(result.stdout)['assignments']), 4)
        with tempfile.TemporaryDirectory() as temp:
            bad = Path(temp) / 'jobs.csv'
            for data in [b.read_text().replace('1.75,50,2', '1.75,50.01,2'), b.read_text() + b.read_text().splitlines()[1]+'\n', 'bad,headers\na,b', b.read_text().replace('1.75,50,2','1.75,0,2')]:
                bad.write_text(data)
                failed = run(a, bad)
                self.assertEqual(failed.returncode, 2)
                self.assertFalse(failed.stdout)

    def test_compatibility(self):
        spool = s('black-175', 50)
        for job in [Job('one','petg','black',175,5,1), Job('two','pla','black',285,5,1)]:
            self.assertFalse(match(spool, job))
