"""Independent assignment enumeration and file-based CLI regressions."""
import copy
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import docket

BASE = Path(__file__).resolve().parent


def assignments(data):
    # Assign an integer semester directly to each course, then test all constraints.
    # If feasible, a serial topological plan needs at most period * pending courses.
    phases = data['calendar']
    done = set(data.get('completed', []))
    rows = [r for r in data['courses'] if r['id'] not in done]
    bound = len(phases) * len(rows)
    choices = [[t for t in range(1, bound + 1)
                if phases[(t-1) % len(phases)]['name'] in row['offered']] for row in rows]
    for vector in product(*choices):
        chosen = dict(zip((r['id'] for r in rows), vector))
        if any(chosen[row['id']] <= chosen[p] for row in rows
               for p in row.get('requires', []) if p not in done):
            continue
        for term in set(vector):
            phase = phases[(term-1) % len(phases)]
            active = [r for r, t in zip(rows, vector) if t == term]
            if len(active) > phase.get('max_courses', len(rows)) or sum(
                    r['credits'] for r in active) > phase['credits']:
                break
        else:
            yield chosen


def tiny():
    rng = random.Random(20261201)
    for case in range(180):
        phases = [dict(name=c, credits=rng.randrange(1, 5), max_courses=rng.randrange(0, 4))
                  for c in 'FS']
        ids = list('ABCD'[:rng.randint(1, 4)])
        yield {"calendar": phases, "completed": ids[:case % 2],
               "courses": [dict(id=i, credits=rng.randint(1, 3),
                                offered=[p['name'] for p in phases if rng.randrange(5) > 0],
                                requires=[p for p in ids if p != i and rng.randrange(10) < 2])
                           for i in ids]}


def call(*args):
    return subprocess.run([sys.executable, '-B', str(BASE/'docket.py'), *map(str,args)],
                          capture_output=True, text=True)


class DocketTests(unittest.TestCase):
    def test_oracle(self):
        for n, spec in enumerate(tiny()):
            with self.subTest(n=n):
                all_plans = list(assignments(spec))
                best = min((max(v.values(), default=0) for v in all_plans), default=None)
                model = docket.parse(spec)
                result = docket.solve(model)
                self.assertEqual(result.get('semesters'), best)
                self.assertEqual(result['status'], 'infeasible' if best is None else 'optimal')
                self.assertEqual(docket.verify(model, result, 500000)['status'], 'verified')
                if best is not None:
                    cooptimal = [v for v in all_plans if max(v.values(), default=0) == best]
                    exact_terms = {k: sorted({v[k] for v in cooptimal}) for k in cooptimal[0]}
                    result = docket.solve(model, alternatives=True)
                    self.assertEqual(result['alternatives'], {'schedule_count': str(len(cooptimal)),
                                                              'possible_semesters': exact_terms})
                    self.assertEqual(docket.verify(model, result, 500000)['claim'], 'optimal')

    def test_checked_calendar_files(self):
        with TemporaryDirectory() as d:
            path = Path(d) / 'proof.json'
            for filename, code in [('meteorology',0), ('greedy',0), ('cycle',1), ('closed',1)]:
                spec = BASE/'examples'/f'{filename}.json'
                result = call('solve', spec, '-o', path)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(call('verify', spec, path).returncode, 0)
                first = path.read_bytes()
                call('solve', spec, '-o', path)
                self.assertEqual(path.read_bytes(), first)
            spec = BASE/'examples/greedy.json'
            self.assertEqual(call('solve',spec,'--budget','1').returncode, 3)
            cert = json.loads(call('solve',spec).stdout)
            self.assertEqual(cert['semesters'], 2)
            # A whole extra cycle preserves feasibility of the remaining semesters.
            cert['schedule'] = [dict(phase=p,credits=0,courses=[]) for p in ['Fall','Spring']] + cert['schedule']
            cert['semesters'] += 2
            path.write_text(json.dumps(cert))
            self.assertIn('shorter',call('verify',spec,path).stderr)
            self.assertEqual(call('verify',BASE/'examples/cycle.json',path).returncode, 2)

    def test_tampered_reason_types(self):
        model = docket.parse(docket.load(BASE/'examples/closed.json'))
        original = docket.solve(model)
        for key, value, nested in [('credits',True,False), ('credits',1.0,False),
                                   ('max_courses',False,True), ('credits',True,True)]:
            forged = copy.deepcopy(original)
            reason = forged['reasons'][0]
            (reason['offering_limits'][0] if nested else reason)[key] = value
            with self.assertRaises(docket.Invalid):
                docket.verify(model, forged, 500000)

    def test_real_catalog_choices(self):
        spec = BASE/'examples/meteorology.json'
        result = call('solve', spec, '--alternatives')
        self.assertEqual(result.returncode, 0, result.stderr)
        cert = json.loads(result.stdout)
        self.assertEqual(cert['alternatives']['schedule_count'], '580')
        self.assertEqual(cert['alternatives']['possible_semesters']['MTEOR 4070'], [8])
        with TemporaryDirectory() as d:
            path = Path(d)/'advising.json'
            path.write_text(result.stdout)
            self.assertEqual(call('verify', spec, path).returncode, 0)
            self.assertEqual(call('verify', spec, path, '--budget', '1').returncode, 3)
            cert['alternatives']['possible_semesters']['MTEOR 4070'].append(4)
            path.write_text(json.dumps(cert))
            self.assertEqual(call('verify', spec, path).returncode, 2)

    def test_preconditions(self):
        data = docket.load(BASE/'examples/greedy.json')
        model = docket.parse(data)
        cert = docket.solve(model)
        for field, value in [('credits', True), ('phase', 'bad'), ('courses',['C'])]:
            changed = copy.deepcopy(cert)
            changed['schedule'][0][field] = value
            with self.assertRaises(docket.Invalid):
                docket.verify(model, changed, 500000)
        for key, value in [('credits', False), ('offered', ['X']), ('requires', ['Z'])]:
            x = copy.deepcopy(data)
            x['courses'][0][key] = value
            with self.assertRaises(docket.Invalid):
                docket.parse(x)


if __name__ == '__main__':
    unittest.main(verbosity=2)
