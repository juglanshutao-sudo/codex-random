import unittest
from rare_count import Counts, ctx


class ComplementTest(unittest.TestCase):
    def test_almost_certain_event_retains_small_signed_error(self):
        model = Counts.build(["1/2"] * 256)
        result = model.report(1)
        expected = ctx.power(2, -256) - ctx.exp(-128)
        self.assertLess(abs(ctx.mpf(result["poisson_error"])/expected - 1), ctx.mpf("1e-22"))
        self.assertLess(ctx.mpf(result["normal_cc_error"]), 0)
