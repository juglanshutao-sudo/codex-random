import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

import patch_parlor as pp

ROOT = Path(__file__).resolve().parents[1]


def paths(cost, start, column):
    """Enumerate paths starting in a given cell without using a recurrence."""
    height, width = cost.shape
    for tail in itertools.product(range(width), repeat=height-start-1):
        columns = (column,) + tail
        if all(abs(a-b) <= 1 for a, b in zip(columns, columns[1:])):
            yield sum(int(cost[y, x]) for y, x in enumerate(columns, start))


def brute_cut(error, top, left):
    if left and top:
        return min(min(paths(error[:, :left], k, k)) +
                   min(paths(error[:top].T, k, k)) - int(error[k, k])
                   for k in range(min(left, top)))
    strip = error[:, :left] if left else error[:top].T
    return min(min(paths(strip, 0, x)) for x in range(strip.shape[1]))


class Cuts(unittest.TestCase):
    def test_against_exhaustive_paths(self):
        random = np.random.default_rng(32)
        for _ in range(12):
            error = random.integers(0, 100, (5, 4))
            for top, left in ((0, 2), (2, 0), (2, 2), (1, 3), (3, 2)):
                mask, cut = pp.boundary(error, top, left)
                self.assertEqual(cut['ssd'], brute_cut(error, top, left))
                self.assertTrue(mask[top:, left:].all())

    def test_corner_is_an_old_region_with_one_connected_turn(self):
        err = np.full((5, 5), 100)
        err[2:, 2] = err[2, 2:] = 0
        mask, cut = pp.boundary(err, 3, 3)
        expected = np.zeros_like(err, dtype=bool)
        expected[2:, 2:] = True
        np.testing.assert_array_equal(mask, expected)
        self.assertEqual(cut['join'], 2)
        self.assertEqual(cut['ssd'], 0)


class Synthesis(unittest.TestCase):
    def test_grid_only_visits_placements_that_add_pixels(self):
        for size, expected in [(1,[0]), (5,[0]), (7,[0]), (8,[0,4]),
                               (11,[0,4]), (12,[0,4,8])]:
            self.assertEqual(list(pp.anchors(size, 7, 3)), expected)

    def test_tiny_outputs_and_unaligned_edges(self):
        src = np.random.default_rng(11).integers(32, 256, (11, 13, 3), dtype=np.uint8)
        for w,h in [(1,1), (1,17), (16,1), (14,19), (20,17)]:
            cfg = pp.Settings(w,h,7,3,14,0.10,8)
            result = pp.quilt(src, cfg)
            self.assertEqual(result.image.shape, (h,w,3))
            self.assertGreaterEqual(result.image.min(), 32)
            self.assertTrue((result.owners >= 0).all())
            self.assertTrue(np.array_equal(result.image, pp.replay(src, result.trace)))

    def test_constant_photograph_retains_one_exact_color(self):
        src = np.full((7,7,3), [8,141,250], dtype=np.uint8)
        result = pp.quilt(src, pp.Settings(17,21,6,5,20,0,23))
        self.assertTrue((result.image == src[0,0]).all())
        self.assertTrue(all(step['chosen_ssd'] == 0 for step in result.trace['placements']))

    def test_source_identity_matters_on_replay(self):
        src = np.zeros((9,9,3), dtype=np.uint8)
        result = pp.quilt(src, pp.Settings(8,12,5,2,6,0.1,3))
        with self.assertRaisesRegex(ValueError, 'source'):
            pp.replay(src+1, result.trace)

    def test_cli_reopens_png_and_repeats_from_seed_and_trace(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = ROOT/'samples/gravel.png'
            def run(*args):
                return subprocess.run([sys.executable, str(ROOT/'patch_parlor.py'), *map(str,args)],
                                      check=True, capture_output=True)
            for directory in [root/'a', root/'b']:
                run('make', source, directory, '--width','91','--height','73','--patch','29',
                    '--overlap','8','--candidates','24','--seed','721')
            run('replay', source, root/'a/trace.json', root/'c.png')
            with Image.open(root/'a/quilt.png') as image:
                ref = np.array(image)
            for path in [root/'b/quilt.png',root/'c.png']:
                with Image.open(path) as image:
                    np.testing.assert_array_equal(np.array(image), ref)
            trace = json.loads((root/'a/trace.json').read_text())
            self.assertEqual((root/'a/trace.json').read_bytes(), (root/'b/trace.json').read_bytes())
            self.assertEqual(len(trace['placements']), 16)
            with Image.open(root/'a/naive.png') as image:
                self.assertFalse(np.array_equal(np.array(image),ref))


if __name__ == '__main__':
    unittest.main()
