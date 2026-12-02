import json
from pathlib import Path
import unittest

from hints import opening
from printpage import render


class OpeningTests(unittest.TestCase):
    def test_rule_orientation_for_all_sizes_and_directions(self):
        from itertools import permutations
        from skyline import SIDES
        for n in (3, 4, 5):
            i = 1
            near = dict(north=(0,i), south=(n-1,i), east=(i,n-1), west=(i,0))
            for side in SIDES:
                for count in range(1, n+1):
                    clues = {s: [0] * n for s in SIDES}
                    clues[side][i] = count
                    hint = opening(clues)
                    self.assertEqual((hint.row, hint.column), near[side])
                    starts = {p[0] for p in permutations(range(1, n+1))
                              if sum(h > max(p[:k], default=0) for k,h in enumerate(p)) == count}
                    self.assertEqual(set(hint.values), starts)

    def test_opening_tracks_real_clue_and_solution(self):
        for folder in sorted(Path('examples').glob('0*')):
            p = json.loads((folder/'puzzle.json').read_text())
            solution = json.loads((folder/'proof.json').read_text())['solution']
            step = opening(p['clues'])
            self.assertEqual(p['clues'][step.side][step.index], step.clue)
            self.assertIn(solution[step.row][step.column], step.values)
            self.assertLess(len(step.values), p['size'])
            printed = render(p)
            self.assertIn(step.reason, printed)
            self.assertIn(step.conclusion, printed)
        self.assertEqual((step.side, step.index, step.values), ('east', 2, (5,)))


class ProgressiveTests(unittest.TestCase):
    def test_every_deduction_matches_an_independent_line_enumeration(self):
        from itertools import permutations
        from hints import steps
        for folder in sorted(Path('examples').glob('0*')):
            puzzle = json.loads((folder/'puzzle.json').read_text())
            solution = json.loads((folder/'proof.json').read_text())['solution']
            n = puzzle['size']
            domains = [[tuple(range(1, n+1)) for _ in range(n)] for _ in range(n)]
            trace = list(steps(puzzle['clues']))
            self.assertGreater(len(trace), n)
            for step in trace:
                axis, i = step.axis, step.index
                coords = [(i,k) if axis == 'row' else (k,i) for k in range(n)]
                line = tuple(domains[r][c] for r,c in coords)
                self.assertEqual(step.before, line)
                sides = ('west','east') if axis == 'row' else ('north','south')
                a, b = (puzzle['clues'][s][i] for s in sides)
                def visible(seq):
                    return sum(x > max(seq[:k], default=0) for k,x in enumerate(seq))
                possible = [p for p in permutations(range(1,n+1))
                            if (not a or visible(p) == a) and (not b or visible(p[::-1]) == b)
                            and all(v in values for v,values in zip(p,line))]
                k = coords.index((step.row,step.column))
                self.assertEqual(tuple(sorted({p[k] for p in possible})), step.after)
                self.assertTrue(set(step.after) < set(line[k]))
                self.assertIn(solution[step.row][step.column], step.after)
                domains[step.row][step.column] = step.after

    def test_unclued_guide_never_invents_facts(self):
        from hints import steps
        doc=json.loads(Path('examples/multiple.json').read_text())
        self.assertEqual(list(steps(doc['clues'])), [])

    def test_cli_guide_allows_leaving_without_spoiling(self):
        import subprocess
        import sys
        args=[sys.executable,'folio.py','guide','examples/03-corner/puzzle.json']
        result=subprocess.run(args,input='q\n',capture_output=True,text=True)
        self.assertEqual(result.returncode,0)
        self.assertIn('先观察',result.stdout)
        self.assertNotIn('因此',result.stdout)
        result=subprocess.run(args,input='\nq\n',capture_output=True,text=True)
        self.assertIn('因此',result.stdout)
        self.assertIn('可行排法',result.stdout)
