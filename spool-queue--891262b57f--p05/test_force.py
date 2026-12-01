import itertools
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from spool_plan import PlanError, compare_forced, read_table, solve
from test_plan import s, j


class ForcedQueueTests(unittest.TestCase):
    def test_public_cli_moves_and_displacement(self):
        root = Path(__file__).resolve().parent
        args = [sys.executable, '-B', root / 'spool_plan.py', root/'examples/rush-spools.csv',
                root/'examples/rush-jobs.csv', '--force']
        changed = json.loads(subprocess.run(args + ['red-rush'], capture_output=True, check=True).stdout)
        self.assertEqual(changed['status'], 'feasible')
        self.assertEqual(changed['delta']['count_by_priority'], [0,-1,1])
        self.assertEqual(changed['delta']['total_assigned_g'], '3.0')
        self.assertEqual(changed['displaced'], ['blue-tag'])
        self.assertEqual(changed['reassigned'], [dict(job='handle', old_spool='A', new_spool='B')])
        self.assertEqual(changed['admitted'], ['red-rush'])
        self.assertEqual(changed['alternative']['spools'][0]['usable_g'], '0.0')
        self.assertEqual(json.loads(subprocess.run(args + ['handle'], capture_output=True, check=True).stdout)['delta']['total_assigned_g'], '0.0')
        bad = subprocess.run(args + ['madeup'], capture_output=True)
        self.assertEqual((bad.returncode, bad.stdout), (2, b''))

    def test_infeasible_witness_ignores_consumption_on_existing_plan(self):
        spools = [s('A', 70), s('red', 110, 'red')]
        case = compare_forced(spools, [j('accepted', 60), j('rush', 80)], 'rush')
        self.assertIsNone(case['alternative'])
        self.assertEqual(case['status'], 'infeasible')
        self.assertEqual(case['witness']['spools'][0]['minimum_extra_usable_g'], '1.0')
        self.assertEqual(case['witness']['spools'][1]['mismatches'], ['color'])
        with self.assertRaises(PlanError):
            compare_forced(spools, [], 'unknown')

    def test_negative_change_and_empty_inventory_witness(self):
        root = Path(__file__).resolve().parent / 'examples'
        result = compare_forced(read_table(root/'spools.csv', True), read_table(root/'jobs.csv', False), 'tag')
        self.assertEqual(result['delta'], dict(count_by_priority=[-1, 0, 1], total_assigned_g='-18.2'))
        self.assertEqual(result['displaced'], ['window'])
        self.assertEqual(compare_forced([], [j('x', 1)], 'x')['witness']['spools'], [])

    def test_forced_oracle_with_minimum_changes(self):
        rng = random.Random(1994)
        for _ in range(60):
            spools = [s(str(i),rng.randint(1, 14), color) for i, color in enumerate(('black','white'))]
            jobs = [j(str(i),rng.randint(1,8),rng.randint(1,3),rng.choice(('*','black','white'))) for i in range(4)]
            baseline = solve(spools, jobs)[0]
            force = rng.randrange(len(jobs))
            candidates = []
            for path in itertools.product((0, 1, None), repeat=4):
                if path[force] is None:
                    continue
                used, counts = [0,0], [0,0,0]
                valid = True
                for job, idx in zip(jobs, path):
                    if idx is None:
                        continue
                    used[idx] += job.grams
                    counts[job.priority-1] += 1
                    valid &= job.color in ('*', spools[idx].color)
                if valid and all(total <= spool.usable for total, spool in zip(used, spools)):
                    unchanged = sum(a == b for a,b in zip(baseline, path))
                    candidates.append((tuple(counts)+(sum(used),unchanged), path))
            if candidates:
                highest = max(score for score,_ in candidates)
                expected = next(path for score,path in candidates if score == highest)
                actual = solve(spools, jobs, required=force, reference=baseline)[0]
                self.assertEqual(actual, expected)
            else:
                with self.assertRaises(PlanError):
                    solve(spools, jobs, required=force, reference=baseline)
