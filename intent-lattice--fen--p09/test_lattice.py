from io import StringIO
from itertools import product
from pathlib import Path
import unittest

from lattice import Context, check, enumerate_lattice


class LatticeTests(unittest.TestCase):
    def test_all_tables_through_3_by_3(self):
        for objects in range(4):
            for attributes in range(4):
                for rows in product(range(1 << attributes), repeat=objects):
                    ctx = Context(range(attributes), range(objects), rows)
                    self.assertTrue(check(ctx)["verified"], (objects, attributes, rows))

    def test_truth_and_counterexamples_by_row(self):
        ctx = Context(("a", "b", "c"), ("w", "x", "y", "z"), (1, 3, 4, 0))
        for left, right in product(range(8), repeat=2):
            result = ctx.query(left, right)
            support = [name for name, row in zip(ctx.objects, ctx.rows) if left & row == left]
            failed = [name for name, row in zip(ctx.objects, ctx.rows)
                      if name in support and right & row != right]
            self.assertEqual(result["support"], support)
            self.assertEqual([w["object"] for w in result["counterexamples"]], failed)
            self.assertEqual(result["vacuous"], not support)
            self.assertEqual(result["holds"], not failed)
        self.assertEqual(ctx.query(1, 6)["counterexamples"],
                         [{"object":"w", "missing":["b", "c"]}, {"object":"x", "missing":["c"]}])

    def test_read_error_and_label_roundtrip(self):
        for bad in ("", "foo,x\n", "object,\n", "object,x,x\n", "object,x\np,2\n",
                    "object,x\np\n", "object,x\n,1\n", "object\np\np\n"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Context.read(StringIO(bad))
        ctx = Context.read(StringIO('object,"x, y"\n张三,1\n'))
        self.assertEqual(ctx.mask(["x, y"]), 1)
        with self.assertRaises(ValueError):
            ctx.mask(["unused"])
        self.assertEqual(ctx.objects, ("张三",))

    def test_sample_and_limits(self):
        path = Path(__file__).parent / "samples" / "divisibility.csv"
        with path.open() as source:
            ctx = Context.read(source)
        self.assertTrue(check(ctx)["verified"])
        with self.assertRaises(ValueError):
            enumerate_lattice(ctx, 1)
        self.assertTrue(ctx.query(ctx.mask(["multiple4"]), ctx.mask(["even"]))["holds"])
        self.assertTrue(ctx.query(ctx.mask(["square", "multiple6"]), ctx.mask(["even"]))["vacuous"])


if __name__ == "__main__":
    unittest.main()
