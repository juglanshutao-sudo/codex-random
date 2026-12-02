import unittest
from itertools import product

import numpy as np

from mosaic import decode, encode, lab, block_mean, expand, reconstruct, measure, direct_minimum


class AnalyticFixtures(unittest.TestCase):
    def test_transfer_anchors(self):
        for code, light in [(0, 0), (0.02, 0.02 / 12.92), (0.5, 0.21404114048223255), (1, 1)]:
            self.assertAlmostEqual(float(decode(code)), light, places=12)
            self.assertAlmostEqual(float(encode(light)), code, places=12)

    def test_reference_colors(self):
        rgb = np.array([[0, 0, 0], [1, 1, 1], [1, 0, 0]], dtype=float)
        np.testing.assert_allclose(lab(rgb), [[0,0,0],[100,0,0],[53.24,80.09,67.20]], atol=.04)

    def test_half_white_opposing_scores(self):
        source = np.tile(np.array([0.,1.,0.,1.])[None,:,None], (2,1,3))
        palette = np.broadcast_to(np.array([128,188])[:,None] / 255, (2,3))
        code = reconstruct(source, 4, "code", "code", palette)
        light = reconstruct(source, 4, "linear", "linear", palette)
        np.testing.assert_allclose(code[0,0], palette[0])
        np.testing.assert_allclose(light[0,0], palette[1])
        a, b = [measure(source, x, 4) for x in [code,light]]
        self.assertGreater(a["tile_y_mae"], b["tile_y_mae"])
        self.assertLess(a["resolved_de76_rms"], b["resolved_de76_rms"])
        self.assertIsNone(a["seam_gradient_mae"])

    def test_partial_tiles_area_weighted(self):
        a = np.arange(15.).reshape(3,5,1)
        m = block_mean(a,2)
        np.testing.assert_allclose(m[:,:,0], [[3,5,6.5],[10.5,12.5,14]])
        self.assertEqual(expand(m,2,a.shape[:2]).shape,a.shape)
        s = np.zeros((2,3,3))
        r = s.copy()
        r[:,-1] = 1
        self.assertAlmostEqual(measure(s,r,2)["tile_y_mae"],1/3)

    def test_first_swatch_for_equal_distances(self):
        s = np.full((1,1,3),.5)
        p = np.array([[1.,1.,1.],[0.,0.,0.]])
        np.testing.assert_allclose(reconstruct(s,1,"code","code",p)[0,0],p[0])

    def test_direct_exhaustive_partial_blocks(self):
        gen = np.random.default_rng(12345)
        source = gen.random((5,7,3))
        palette = gen.random((5,3))
        for block, domain in product([1,2,4,10], ["code","linear"]):
            rendered = reconstruct(source,block,domain,domain,palette)
            # Scalar-style oracle checks individual chosen colors, independent of block_mean.
            pixels = source if domain=="code" else decode(source)
            swatches = palette if domain=="code" else decode(palette)
            for y in range(0,5,block):
                for x in range(0,7,block):
                    tile = pixels[y:y+block,x:x+block]
                    costs = [np.sum((tile-color)**2) for color in swatches]
                    np.testing.assert_allclose(rendered[y,x],palette[np.argmin(costs)])
            if domain=="linear":
                expected = np.mean((decode(source)-decode(rendered))**2)
                self.assertAlmostEqual(direct_minimum(source,palette,block),expected,places=13)

    def test_aligned_and_misaligned_edges(self):
        source = np.zeros((4,12,3))
        source[:,4:] = 1
        for domain in ["linear","code"]:
            out = reconstruct(source,4,domain,"free",None)
            self.assertAlmostEqual(measure(source,out,4)["seam_gradient_mae"],0)
        source[:,4:6] = 0
        out = reconstruct(source,4,"linear","free",None)
        self.assertAlmostEqual(measure(source,out,4)["seam_gradient_mae"],0.5,places=12)

    def test_conservation_and_constants(self):
        gen = np.random.default_rng(23)
        for source in [gen.random((9,13,3)), np.full((9,13,3),.12)]:
            out = reconstruct(source,5,"linear","free",None)
            self.assertLess(measure(source,out,5)["tile_y_mae"],1e-13)
        np.testing.assert_allclose(out,source)


if __name__ == "__main__":
    unittest.main()
