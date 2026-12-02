import csv
import gzip
import io
import math
from decimal import Decimal, localcontext
from pathlib import Path
import tempfile
import unittest

from census import FIELDS, trial_rows
from ertl import ertl
from frontier import evaluate, inspect_stream, score_row, summarize_group
from sketch import M


def series_reference(registers, width):
    # Direct series from Ertl equations (32), (33), (37) at high precision.
    # These terms are summed by exponent; no recurrence over the rank histogram.
    with localcontext() as ctx:
        ctx.prec = 65
        m = Decimal(M)
        two = Decimal(2)
        q = width-6
        empty = Decimal(registers.count(0))/m
        unsaturated = 1-Decimal(registers.count(q+1))/m
        sigma = empty + sum(two**(k-1) * empty**(2**k) for k in range(1,15))
        tau = Decimal(1)-unsaturated
        for k in range(1,60):
            tau -= (1-unsaturated**(two**-k))**2 * two**-k
        norm = sum(two**-r for r in registers if 1 <= r <= q)
        norm += m*sigma + m*two**-q*tau/3
        return float(m*m/(2*two.ln()*norm))


class RangeTests(unittest.TestCase):
    def test_empty_full_and_flat_interior(self):
        self.assertEqual(ertl(bytes(64), 10), 0)
        self.assertIsNone(ertl(bytes([5])*64, 10))
        for rank in range(1,5):
            self.assertAlmostEqual(ertl(bytes([rank])*64,10), 2**rank*M/(2*math.log(2)))
        with self.assertRaises(ValueError):
            ertl(b"\x06"*64,10)
        with self.assertRaises(ValueError):
            ertl(bytes(63),10)

    def test_decimal_series_at_two_ends(self):
        for width in (10,16,64):
            ceiling = width-5
            for registers in ([0]*63+[1], [1]+[ceiling]*63,
                              [0,1,2,ceiling]*16):
                self.assertTrue(math.isclose(ertl(registers,width),series_reference(registers,width),
                                             rel_tol=2e-14))

    def test_all_and_conditional_denominators(self):
        base = dict(width=10, n=8192, raw=1500, small=1500)
        group = summarize_group([dict(base, ertl=8000),dict(base, ertl=None)])
        self.assertEqual((group["total"],group["finite"],group["fully_saturated"]), (2,1,1))
        self.assertIsNone(group["ertl_all_rrmse"])
        self.assertAlmostEqual(group["ertl_common_rrmse"],192/8192)
        all_full = summarize_group([dict(base,ertl=None)])
        self.assertIsNone(all_full["small_common_rrmse"])
        self.assertIsNotNone(all_full["small_all_rrmse"])
        empty = summarize_group([dict(width=64,n=0,raw=45.376,small=0,ertl=0)])
        self.assertIsNone(empty["ertl_all_rrmse"])
        self.assertEqual(empty["ertl_all_mean_estimate"],0)

    def test_saturation_and_input_priors(self):
        args = inspect_stream(map(str, range(16384)), 12, 0)
        self.assertIsNone(args["ertl"])
        self.assertEqual(args["ertl_status"],"fully_saturated")
        self.assertEqual((args["distinct_lower_bound"],args["distinct_upper_bound"]), (64,16384))
        small = inspect_stream(io.StringIO("1\n1\n1\n"), 12, 0)
        self.assertEqual((small["distinct_lower_bound"],small["distinct_upper_bound"]), (1,3))

    def test_corrupt_and_incomplete_study_rejected(self):
        row = next(trial_rows(0,(10,),(1,)))
        corrupted = dict(row, branch="raw")
        with self.assertRaisesRegex(ValueError, "disagree"):
            score_row(corrupted)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"input.gz"
            output = Path(tmp)/"out"
            with gzip.open(path,"wt") as stream:
                writer = csv.DictWriter(stream,fieldnames=FIELDS)
                writer.writeheader()
                writer.writerow(row)
            with self.assertRaisesRegex(ValueError,"one observation"):
                evaluate(path,output)
            self.assertFalse(output.exists())
