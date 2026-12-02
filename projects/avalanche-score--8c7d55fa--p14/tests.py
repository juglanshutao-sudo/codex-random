import itertools
import unittest

from avalanche import settle


def serial_oracle(grid):
    """Deliberately pick only the last legal cell each iteration."""
    n = len(grid)
    g = [row[:] for row in grid]
    odometer = [0] * (n * n)
    while True:
        legal = [(x, y) for y in range(n) for x in range(n) if g[y][x] >= 4]
        if not legal:
            return g, odometer
        x, y = legal[-1]
        g[y][x] -= 4
        odometer[y*n+x] += 1
        for a, b in ((x,y-1),(x,y+1),(x-1,y),(x+1,y)):
            if 0 <= a < n and 0 <= b < n:
                g[b][a] += 1


class Waves(unittest.TestCase):
    def test_all_tiny_stable_beds_and_four_drop_sites(self):
        for initial in itertools.product(range(4), repeat=4):
            for site in range(4):
                grid = [list(initial[:2]), list(initial[2:])]
                grid[site//2][site%2] += 6
                target, counts = serial_oracle(grid)
                mass = sum(map(sum, grid))
                waves = settle(grid)
                self.assertEqual(grid, target)
                self.assertEqual(mass, sum(map(sum, target))+sum(w['lost'] for w in waves))
                fired = [i for w in waves for i in w['sites']]
                self.assertEqual(counts, [fired.count(i) for i in range(4)])
                for w in waves:
                    self.assertEqual(w['before']-w['lost'], w['after'])

    def test_parallel_clock(self):
        # The centre fires only ONCE even when it holds eight grains.
        g = [[0,0,0],[0,8,0],[0,0,0]]
        self.assertEqual([w['sites'] for w in settle(g)], [[4],[4]])

    def test_boundary_and_rest(self):
        g = [[3]]
        self.assertEqual(settle(g), [])
        g[0][0] += 1
        self.assertEqual(settle(g)[0]['lost'], 4)
        self.assertEqual(g, [[0]])

    def test_finals_do_not_identify_the_music(self):
        g = [[4,4],[0,0]]
        waves = settle(g)
        self.assertEqual(waves[0]['sites'], [0,1])
        self.assertEqual(len(waves), 1)
        self.assertEqual(sum(serial_oracle([[4,4],[0,0]])[1]), 2)


class Performance(unittest.TestCase):
    def setUp(self):
        import json
        from pathlib import Path
        from music import compile_score
        self.score = json.loads(Path(__file__).with_name('score.json').read_text())
        self.ledger = compile_score(self.score)

    def test_seed_and_carry(self):
        from music import compile_score
        again = compile_score(self.score)
        self.assertEqual(self.ledger, again)
        self.score['seed'] += 1
        different = compile_score(self.score)
        self.assertNotEqual(self.ledger['initial'], different['initial'])
        self.assertNotEqual(self.ledger['drops'][0]['waves'], different['drops'][0]['waves'])
        drops = self.ledger['drops']
        for a,b in zip(drops,drops[1:]):
            self.assertEqual(a['after'], b['before'])

    def test_sample_clock_chapters_and_causal_voices(self):
        ids = set()
        for act in self.ledger['acts']:
            events = [e for d in self.ledger['drops'] if d['id'].split('.')[0]==act['id']
                      for e in d['waves']]
            frames = [e['at'] for e in events]
            self.assertEqual(sorted(set(frames)), frames)
            self.assertGreaterEqual(frames[0], act['start'])
            self.assertLess(frames[-1], act['end'])
            for e in events:
                self.assertNotIn(e['id'], ids)
                ids.add(e['id'])
                self.assertEqual(e['voices'][0]['kind'], act['voice'])
                self.assertEqual(any(v['kind']=='rim' for v in e['voices']), e['lost'] > 0)

    def test_completely_stable_score_is_silent_after_normalization(self):
        from music import compile_score, pcm
        for a in self.score['acts']:
            a['drops'] = []
        self.assertFalse(pcm(compile_score(self.score)).any())

    def test_invalid_mass_and_unknown_trace(self):
        from music import compile_score
        from perform import trace
        self.score['acts'][0]['drops'][0][3] = -2
        with self.assertRaisesRegex(ValueError, 'out of range'):
            compile_score(self.score)
        with self.assertRaisesRegex(ValueError, 'unknown wave ID'):
            trace(self.ledger,'II.00.00')
