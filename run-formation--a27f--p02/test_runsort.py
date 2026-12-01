import itertools
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evidence.spike import reference_runs
from runsort import (Formation, METHODS, RECORD, external_sort,
                     generate, records, replacement_runs)


def pack(keys):
    return b"".join(RECORD.pack(key, i) for i, key in enumerate(keys))


class RunTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.src = self.directory / "in"
        self.dst = self.directory / "out"

    def test_initial_runs_match_independent_scan(self):
        for size in range(5):
            for keys in itertools.product((-1, 0, 1), repeat=size):
                for slots in (1, 2, 3):
                    stats = Formation()
                    items = iter((key, i) for i, key in enumerate(keys))
                    paths = replacement_runs(items, slots, self.directory, stats)
                    actual = []
                    for path in paths:
                        with path.open("rb") as stream:
                            actual.append(list(records(stream)))
                        path.unlink()
                    self.assertEqual(actual, reference_runs(keys, slots))
                    self.assertEqual(stats.peak_slots, min(slots, size))

    def test_chunk_and_replacement_boundaries(self):
        for size, slots in itertools.product((0, 1, 4, 5, 17), (1, 4, 5)):
            for shape in ("ascending", "descending", "equal"):
                generate(self.src, shape, size, 0)
                for method in METHODS:
                    metrics = external_sort(self.src, self.dst, method, slots, 3)
                    info = metrics["formation"]
                    if method == "replacement" and shape != "descending":
                        expected = [size] if size else []
                    else:
                        expected = [min(slots, size - i) for i in range(0, size, slots)]
                    self.assertEqual(info["lengths"], expected)
                    self.assertEqual(info["traffic"], {"read": size * 16, "written": size * 16})
                    self.assertEqual(info["peak_slots"], min(size, slots))

    def test_three_way_traffic_singleton_and_ties(self):
        keys = (4, 0, 0, -9, 4, -9, 2)
        self.src.write_bytes(pack(keys))
        stats = external_sort(self.src, self.dst, "chunk", 2, 3)
        self.assertEqual([p["group_sizes"] for p in stats["passes"]], [[3, 1], [2]])
        for p, expected in zip(stats["passes"], [96, 112], strict=True):
            self.assertEqual(p["traffic"], {"read": expected, "written": expected})
        with self.dst.open("rb") as stream:
            self.assertEqual(list(records(stream)), sorted((v, i) for i, v in enumerate(keys)))

    def test_truncation_preserves_destination_and_cleans_scratch(self):
        for method in METHODS:
            self.src.write_bytes(pack(range(13)) + b"short")
            self.dst.write_bytes(b"previous result")
            with self.assertRaisesRegex(ValueError, "truncated"):
                external_sort(self.src, self.dst, method, 2, 2)
            self.assertEqual(self.dst.read_bytes(), b"previous result")
            self.assertEqual(set(self.directory.iterdir()), {self.src, self.dst})

    def test_invalid_budget_and_input_alias(self):
        self.src.write_bytes(pack([5]))
        for slots, fan_in in ((0, 3), (3, 1)):
            with self.assertRaises(ValueError):
                external_sort(self.src, self.dst, "replacement", slots, fan_in)
        with self.assertRaises(ValueError):
            external_sort(self.src, self.src, "chunk", 3, 2)
        self.assertEqual(self.src.read_bytes(), pack([5]))

    def test_external_tie_breaker_is_preserved(self):
        data = [(4, 17), (4, 5), (2, 30), (4, 3)]
        self.src.write_bytes(b"".join(RECORD.pack(*r) for r in data))
        for method in METHODS:
            external_sort(self.src, self.dst, method, 2, 3)
            with self.dst.open("rb") as stream:
                self.assertEqual(list(records(stream)), [(2, 30), (4, 3), (4, 5), (4, 17)])

    def test_int64_extremes_and_regeneration(self):
        keys = [2**63-1, -2**63, -1, 0, 2**63-1, -2**63]
        self.src.write_bytes(pack(keys))
        for method in METHODS:
            external_sort(self.src, self.dst, method, 1, 2)
            with self.dst.open("rb") as stream:
                self.assertEqual(list(records(stream)), sorted((v, i) for i, v in enumerate(keys)))
        generate(self.src, "uniform", 25, 21)
        generate(self.dst, "uniform", 25, 21)
        self.assertEqual(self.src.read_bytes(), self.dst.read_bytes())


if __name__ == "__main__":
    unittest.main()
