import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from halftone import METHODS, binarize, box_mean, load_target, write_binary


class HalftoneTests(unittest.TestCase):
    def test_binary_invariant(self):
        for shape in [(1, 1), (1, 17), (15, 1), (13, 27)]:
            clean = np.indices(shape).sum(0) % 2
            for method in METHODS:
                np.testing.assert_array_equal(binarize(clean, method), clean)

    def test_phase_contrast_reversal(self):
        y, x = np.indices((16, 24))
        hi = (x+y)%2 == 0
        target = np.where(hi, .7, .3)
        for shift, contrast in [(0, 1), (1, -.1875)]:
            out = binarize(target, 'bayer', (shift, 0))
            self.assertEqual(out.mean(), .5)
            self.assertEqual(out[hi].mean()-out[~hi].mean(), contrast)

    def test_valid_windows(self):
        a = np.arange(30).reshape(6, 5) / 29
        direct = [[a[i:i+3, j:j+3].mean() for j in range(3)] for i in range(4)]
        np.testing.assert_allclose(box_mean(a, 3), direct)

    def test_diagonal_target_includes_all_exact_boundary_pixels(self):
        from experiment import run
        with TemporaryDirectory() as tmp:
            run(Path(tmp), 32)
            with Image.open(Path(tmp) / 'images' / 'edge-45-source.png') as src:
                pixels = np.asarray(src)
            boundary = np.fliplr(pixels).diagonal()
            np.testing.assert_array_equal(boundary, np.full(32, 77))

    def test_image_contract(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/'sample.png'
            write_binary(p, np.array([[True, False]]))
            with Image.open(p) as f:
                self.assertEqual(f.mode, '1')
                self.assertEqual([f.getpixel((0, 0)), f.getpixel((1, 0))], [0, 255])
            self.assertEqual(p.read_bytes()[24:26], bytes([1,0]))
            Image.new('RGBA', (3, 3), (0, 0, 0, 0)).save(p)
            self.assertTrue((load_target(p) == 0).all())


if __name__ == '__main__':
    unittest.main()
