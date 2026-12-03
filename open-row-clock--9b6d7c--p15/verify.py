"""Deterministic acceptance and fault-injection checks. Run from the project root."""
import copy
import itertools
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from clock import compare, load_json, validate
from tickcheck import check


def case(rows, ticks, cost=(2, 2, 1)):
    return {'costs': dict(zip(('ACT', 'PRE', 'RD'), cost)),
            'requests': [dict(id=f'r{i}', row=row, arrival=t)
                         for i, (row, t) in enumerate(zip(rows, ticks))]}


def ends(data):
    report = compare(validate(data))
    check(data, report)
    return [[(r['id'], r['end']) for r in trace['services']] for trace in report.values()]


class BankTests(unittest.TestCase):
    def test_paper_standard(self):
        self.assertEqual(ends(load_json('examples/standard.json')), [
            [('A0', 3), ('B0', 8), ('A1', 13)],
            [('A0', 3), ('A1', 4), ('B0', 9)]])

    def test_cold_then_all_hits(self):
        data = case('AAA', (0, 0, 0))
        for trace in compare(data).values():
            self.assertEqual([(c['op'], c['row']) for c in trace['commands']],
                             [('ACT', 'A'), ('RD', 'A'), ('RD', 'A'), ('RD', 'A')])
        target = [('r0', 3), ('r1', 4), ('r2', 5)]
        self.assertEqual(ends(data), [target, target])

    def test_all_conflicts(self):
        target = [('r0', 3), ('r1', 8), ('r2', 13)]
        self.assertEqual(ends(case('ABC', (0, 1, 2))), [target, target])

    def test_idle_keeps_row_unsorted_input(self):
        data = load_json('examples/idle.json')
        target = [('open', 13), ('return', 102), ('turn', 109)]
        self.assertEqual(ends(data), [target, target])
        for trace in compare(data).values():
            self.assertTrue(trace['services'][1]['hit'])
            self.assertEqual(trace['services'][1]['wait'], 0)

    def test_arrival_on_decision_vs_in_precharge(self):
        self.assertEqual(ends(case('ABA', (0, 1, 3)))[1],
                         [('r0', 3), ('r2', 4), ('r1', 9)])
        self.assertEqual(ends(case('ABA', (0, 1, 4)))[1],
                         [('r0', 3), ('r1', 8), ('r2', 13)])

    def test_multihit_counterexample(self):
        data = load_json('examples/hot.json')
        trace = compare(data)
        check(data, trace)
        self.assertEqual((trace['fifo']['finish'], trace['hit_first']['finish']), (16, 12))
        b0 = [next(r for r in run['services'] if r['id'] == 'B0') for run in trace.values()]
        self.assertEqual([(r['wait'], r['service'], r['response']) for r in b0],
                         [(2, 5, 7), (6, 5, 11)])
        self.assertEqual([r['id'] for r in trace['hit_first']['services'] if 'B0' in r['passed']],
                         ['A1', 'A2', 'A3', 'A4'])

    def test_tampered_fields(self):
        data = case('ABA', (0, 0, 0))
        edits = [('commands', 0, 'end', 1), ('commands', 1, 'row', 'B'),
                 ('services', 0, 'wait', False), ('services', 1, 'passed', []),
                 ('services', 1, 'open_before', None), ('services', 1, 'response', 0)]
        for section, i, key, corrupt in edits:
            with self.subTest(key=key):
                trace = compare(data)
                trace['hit_first'][section][i][key] = corrupt
                with self.assertRaises(ValueError):
                    check(data, trace)

    def test_exhaustive_small_queues(self):
        # All ordered input lists of 1..3 entries over two rows and three arrival times.
        alphabet = list(itertools.product('AB', (0, 1, 3)))
        count = 0
        for count_req in (1, 2, 3):
            for sequence in itertools.product(alphabet, repeat=count_req):
                rows, ticks = zip(*sequence)
                for costs in ((2, 2, 1), (3, 1, 2)):
                    data = case(rows, ticks, costs)
                    check(data, compare(data))
                    count += 1
        self.assertEqual(count, 516)

    def test_declared_limits(self):
        d = case([f'row{i}' for i in range(128)], (10000,)*128, (64, 64, 64))
        check(validate(d), compare(d))
        self.assertEqual(compare(d)['fifo']['finish'], 10000 + 128*192 - 64)

    def test_reject_bad_inputs(self):
        good = case('AB', (0, 0))
        paths = [(('costs', 'RD'), 0), (('costs', 'ACT'), True), (('costs', 'PRE'), 65),
                 (('requests', 0, 'arrival'), -1), (('requests', 0, 'arrival'), 1.0),
                 (('requests', 0, 'arrival'), 10001), (('requests', 1, 'id'), 'r0'),
                 (('requests', 0, 'row'), ''), (('requests', 0, 'id'), 'bad\nID'),
                 (('requests', 0, 'typo'), 0), (('requests',), []),
                 (('requests',), [good['requests'][0]]*129)]
        for parts, value in paths:
            d = copy.deepcopy(good)
            obj = d
            for name in parts[:-1]:
                obj = obj[name]
            obj[parts[-1]] = value
            with self.subTest(parts=parts), self.assertRaises(ValueError):
                validate(d)

    def test_cli_rejects_duplicate_field_and_unknown_focus(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, 'bad.json')
            path.write_text('{"costs":0,"costs":1}', encoding='utf-8')
            for args, message in [([str(path)], '重复字段'),
                                  (['examples/hot.json', '--focus', 'unknown'], '找不到请求')]:
                process = subprocess.run([sys.executable, '-B', 'clock.py', *args],
                                         capture_output=True, text=True)
                self.assertEqual(process.returncode, 2)
                self.assertIn(message, process.stderr)
                self.assertEqual(process.stdout, '')


if __name__ == '__main__':
    unittest.main(verbosity=2)
