import tempfile
import unittest
from pathlib import Path


class JournalTests(unittest.TestCase):
    def setUp(self):
        import kiln
        self.k = kiln
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "state.jk"

    def test_unfinished_batch_is_invisible(self):
        k, path = self.k, self.path
        k.append(path, [["set", "ore", "12"]])
        first = path.stat().st_size
        k.append(path, [["del", "ore"], ["set", "券", "3"]])
        complete = path.read_bytes()
        for cut in range(first + 1, len(complete)):
            path.write_bytes(complete[:cut])
            result = k.inspect(path)
            self.assertEqual((result.status, result.valid_end, result.state),
                             ("torn_tail", first, {"ore": "12"}), cut)
        path.write_bytes(complete)
        self.assertEqual(k.inspect(path).state, {"券": "3"})

    def test_crc_failure_refuses_repair_and_append(self):
        k, path = self.k, self.path
        k.append(path, [["set", "a", "chalk"]])
        k.append(path, [["set", "b", "sand"]])
        damaged = path.read_bytes().replace(b"chalk", b"CHALK")
        path.write_bytes(damaged)
        self.assertEqual(k.inspect(path).status, "corrupt")
        for operation in [k.repair, k.compact, lambda p: k.append(p, [["del", "a"]])]:
            with self.assertRaises(ValueError):
                operation(path)
            self.assertEqual(path.read_bytes(), damaged)

    def test_repair_compact_reopen(self):
        k, path = self.k, self.path
        k.append(path, [["set", "oxide", "old"]])
        k.append(path, [["set", "oxide", "new"], ["set", "wire", "short"]])
        end = path.stat().st_size
        k.append(path, [["del", "wire"]])
        path.write_bytes(path.read_bytes()[:-1])
        self.assertGreater(k.repair(path)["removed_bytes"], 0)
        self.assertEqual(path.stat().st_size, end)
        result = k.compact(path)
        self.assertLess(result["after_bytes"], result["before_bytes"])
        self.assertEqual(k.inspect(path).state, {"oxide": "new", "wire": "short"})
        k.append(path, [["del", "wire"]])
        self.assertEqual(k.inspect(path).state, {"oxide": "new"})

if __name__ == "__main__":
    unittest.main()
