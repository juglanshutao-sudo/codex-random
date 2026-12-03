"""Closure witnesses and a finite-graph oracle independent of rewriting."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import unittest

from fork_normal import analyze
from proof import replay
from search import bounded_search
from terms import Term, Rule, read_rules

EXAMPLE = Path(__file__).with_name('examples') / 'closed-cycles.trs'


class ClosedSets(unittest.TestCase):
    def setUp(self):
        self.rules = read_rules(EXAMPLE.read_text())
        self.cert = analyze(self.rules, 1, 2)

    def test_tight_budgets_and_closed_loop(self):
        self.assertEqual(replay(self.rules, self.cert), 'nonconfluent')
        self.assertEqual(self.cert['forks'][0]['result']['sets'][0][1]['position'], [1])
        for depth, states in [(0, 2), (1, 1)]:
            c = analyze(self.rules, depth, states)
            self.assertEqual(replay(self.rules, c), 'unknown')
        rules = read_rules('l: s -> x\nr: s -> y\nloop: x -> x\nspin: y -> y')
        self.assertEqual(replay(rules, analyze(rules, 0, 1)), 'nonconfluent')

    def test_forged_witnesses(self):
        for mutation in ('omit', 'parent', 'self-parent', 'position', 'fake', 'dup', 'other-root',
                         'wrong-rule', 'depth', 'states', 'version'):
            c = deepcopy(self.cert)
            left, right = c['forks'][0]['result']['sets']
            if mutation == 'omit':
                left.pop()
            elif mutation == 'parent':
                left[1]['parent'] = False
            elif mutation == 'self-parent':
                left[1]['parent'] = 1
            elif mutation == 'position':
                left[1]['position'] = []
            elif mutation == 'fake':
                left[1]['term'] = 'box(changed)'
            elif mutation == 'dup':
                c['bounds']['states'] = 3
                left.append(left[1])
            elif mutation == 'other-root':
                right[0] = left[0]
            elif mutation == 'wrong-rule':
                left[1]['rule'] = 'rTick'
            elif mutation == 'depth':
                c['bounds']['depth'] = 0
            elif mutation == 'states':
                c['bounds']['states'] = 1
            else:
                c['format'] = 'fork-normal/1'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                replay(self.rules, c)

    def test_intersection_and_escape(self):
        rules = read_rules('l: s -> a\nr: s -> b\nx: a -> c\ny: b -> c')
        c = analyze(rules, 1, 2)
        self.assertEqual(replay(rules, c), 'locally-confluent')
        entry = c['forks'][0]
        c['verdict'] = 'nonconfluent'
        sets = [[dict(term=root), dict(term='c', parent=0, rule=rule, position=[])]
                for root, rule in [('a','x'), ('b','y')]]
        entry['result'] = dict(status='disjoint-closed-sets', sets=sets)
        with self.assertRaisesRegex(ValueError, 'intersect'):
            replay(rules, c)
        # Retaining a local cycle while omitting a second enabled rewrite cannot certify closure.
        extra = read_rules(EXAMPLE.read_text() + '\nexit: l1 -> r0')
        candidate = analyze(extra, 2, 3)
        self.assertEqual(candidate['forks'][0]['result']['status'], 'joined')
        candidate['forks'][0]['result'] = self.cert['forks'][0]['result']
        with self.assertRaisesRegex(ValueError, 'misses successor'):
            replay(extra, candidate)

    def test_all_three_vertex_graphs(self):
        # For all 2^9 directed graphs (loops included), calculate reflexive
        # transitive closure as Boolean matrices, then inspect the TRS result.
        vertices = [Term('a'), Term('b'), Term('c')]
        edges = list(product(range(3), repeat=2))
        for mask in range(1 << len(edges)):
            graph = [[i == j for j in range(3)] for i in range(3)]
            rules = []
            for bit, (i, j) in enumerate(edges):
                if mask & (1 << bit):
                    graph[i][j] = True
                    rules.append(Rule(f'r{bit}', vertices[i], vertices[j]))
            for k, i, j in product(range(3), repeat=3):
                graph[i][j] |= graph[i][k] and graph[k][j]
            result = bounded_search(rules, vertices[0], vertices[1], 2, 3)
            status = result['status']
            with self.subTest(mask=mask):
                self.assertNotEqual(status, 'unknown')
                if status == 'disjoint-closed-sets':
                    self.assertFalse(any(a and b for a, b in zip(graph[0], graph[1])))
                    for side, nodes in enumerate(result['sets']):
                        self.assertEqual({n['term'] for n in nodes},
                                         {str(t) for t, reachable in zip(vertices, graph[side]) if reachable})
                elif status == 'joined':
                    self.assertTrue(any(a and b for a, b in zip(graph[0], graph[1])))
                else:
                    self.assertEqual(status, 'distinct-normal-forms')
                    normal = {str(t) for t in vertices if all(r.lhs != t for r in rules)}
                    ends = [p[-1]['result'] if p else str(vertices[i]) for i, p in enumerate(result['paths'])]
                    self.assertTrue(set(ends) <= normal)
                    self.assertNotEqual(*ends)
