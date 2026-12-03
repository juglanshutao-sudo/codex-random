import copy
import itertools
import unittest

from model import Invalid, Meter, Pair
from test_rww import example, path_value
from trim import trim_package
from verify import verify_trim


class TrimTests(unittest.TestCase):
    def test_projection_preserves_each_series(self):
        pair = Pair(example("support-trim"))
        record = trim_package(pair, Meter())
        self.assertEqual(verify_trim(pair, record, Meter())["status"], "verified")
        self.assertEqual(record["states"]["left"], dict(kept=[1], unreachable=[0, 3], reachable_without_final=[2]))
        self.assertEqual(record["states"]["right"]["kept"], [])
        compact = Pair(record["model"])
        for size in range(5):
            for word in itertools.product(pair.alphabet, repeat=size):
                for src, dst in ((pair.left, compact.left), (pair.right, compact.right)):
                    self.assertEqual(path_value(src, word), path_value(dst, word))

    def test_reject_substituted_map_coefficient_and_source(self):
        pair = Pair(example("support-trim"))
        original = trim_package(pair, Meter())
        for change in ("boolean", "swapped", "coefficient", "zero", "source"):
            record = copy.deepcopy(original)
            if change == "boolean":
                record["states"]["left"]["kept"] = [True]
            elif change == "swapped":
                record["states"]["left"]["unreachable"].reverse()
            elif change == "source":
                record["source_sha256"] = "0" * 64
            else:
                side = "left" if change == "coefficient" else "right"
                record["model"][side]["transitions"]["tick"] = [["7"]]
                record["projected_sha256"] = Pair(record["model"]).digest
            with self.subTest(change=change), self.assertRaises(Invalid):
                verify_trim(pair, record, Meter())

    def test_empty_alphabet_and_reachable_zero_series_by_cancellation(self):
        for name in ("empty-witness", "cancel"):
            pair = Pair(example(name))
            record = trim_package(pair, Meter())
            self.assertEqual(verify_trim(pair, record, Meter())["status"], "verified")
            self.assertEqual(len(record["states"]["left"]["kept"]), pair.cut)
