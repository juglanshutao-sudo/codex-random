from copy import deepcopy
import itertools
import random
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from skyline import SIDES, enumerate_solutions, generate, observed, visible


class SkylineTests(unittest.TestCase):
    def test_crosscheck_against_independent_small_oracle(self):
        rng = random.Random(137)
        perms = list(itertools.permutations((1, 2, 3)))
        latin = [g for g in itertools.product(perms, repeat=3)
                 if all(set(col) == {1, 2, 3} for col in zip(*g))]
        def skyline(seq):
            return sum(all(v > p for p in seq[:i]) for i, v in enumerate(seq))
        for _ in range(80):
            clues = {s: [rng.choice((0, 0, 0, 1, 2, 3)) for _ in range(3)] for s in SIDES}
            expected = []
            for g in latin:
                views = dict(north=list(zip(*g)), east=[row[::-1] for row in g],
                             west=g, south=[col[::-1] for col in zip(*g)])
                if all(not c or skyline(v) == c for s in SIDES for c, v in zip(clues[s], views[s])):
                    expected.append(g)
            self.assertEqual(set(enumerate_solutions(clues, None)[0]), set(expected))

    def test_rejects_tampered_and_incomplete_certificates(self):
        from verify import verify
        puzzle, proof = generate(4, 18)
        verify(puzzle, proof)
        edits = [lambda p: p['surviving_prefixes'].__setitem__(-1, True),
                 lambda p: p['essential'].pop(),
                 lambda p: p['essential'][0].update(alternative=p['solution']),
                 lambda p: p['solution'][0].__setitem__(0, 0)]
        for edit in edits:
            forged = deepcopy(proof)
            edit(forged)
            with self.assertRaises(ValueError):
                verify(puzzle, forged)

    def test_views_count_records(self):
        self.assertEqual(visible((2, 1, 4, 3)), 2)
        grid = [(3, 2, 1), (2, 1, 3), (1, 3, 2)]
        self.assertEqual(observed(grid), dict(north=[1, 2, 2], east=[3, 1, 2],
                         south=[3, 1, 2], west=[1, 2, 2]))

    def test_all_latin_squares_small(self):
        expected = {3: 12, 4: 576}
        for n, count in expected.items():
            clues = {side: [0] * n for side in SIDES}
            rows, _ = enumerate_solutions(clues, limit=None)
            self.assertEqual(len(rows), count)
            self.assertEqual(len(set(rows)), count)

    def test_impossible_opposite_ones(self):
        clues = {side: [0] * 3 for side in SIDES}
        clues['west'][0] = clues['east'][0] = 1
        self.assertEqual(enumerate_solutions(clues)[0], [])

    def test_generated_unique_every_clue_essential(self):
        for n, seed in itertools.product((3, 4, 5), (7, 42)):
            puzzle, proof = generate(n, seed)
            self.assertEqual(generate(n, seed), (puzzle, proof))
            self.assertEqual(len(enumerate_solutions(puzzle['clues'])[0]), 1)
            for item in proof['essential']:
                clues = {s: v[:] for s, v in puzzle['clues'].items()}
                clues[item['side']][item['index']] = 0
                self.assertEqual(len(enumerate_solutions(clues)[0]), 2)
                self.assertNotEqual(item['alternative'], proof['solution'])
            self.assertEqual(sum(bool(v) for a in puzzle['clues'].values() for v in a),
                             len(proof['essential']))

    def test_cli_full_round(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name) / 'folio'
            cli = [sys.executable, 'folio.py']
            subprocess.run(cli + ['make', '--size', '4', '--seed', '9', '--out', str(folder)], check=True)
            puzzle = folder / 'puzzle.json'
            proof = folder / 'proof.json'
            self.assertNotIn('solution', json.loads(puzzle.read_text()))
            solution = json.loads(proof.read_text())['solution']
            result = subprocess.run(cli + ['play', str(puzzle)], text=True, capture_output=True,
                input='\n'.join(''.join(map(str,row)) for row in solution)+'\n')
            self.assertEqual(result.returncode, 0)
            self.assertIn('完成', result.stdout)
            subprocess.run([sys.executable, 'verify.py', str(puzzle), str(proof)], check=True)
            self.assertTrue((folder / 'puzzle.svg').exists())
            self.assertTrue((folder / 'answer.svg').exists())
