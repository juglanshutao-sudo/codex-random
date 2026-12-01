import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import engine
from engine import Vault, create
from format_pages import PAGE, Corrupt, decode_node, encode_node, root_image, write_at


class VaultTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "index.pv"
        create(self.path)

    def test_random_batches_match_sorted_dict_after_every_reopen(self):
        rng = random.Random(9895)
        keys = [f"{i:03d}" for i in range(150)] + ["雨", "😅", "a\0b", "é", "é"]
        state = {}
        for epoch in range(60):
            tx = []
            for _ in range(25):
                key = rng.choice(keys)
                if rng.random() < .34:
                    tx.append(["del", key])
                    state.pop(key, None)
                else:
                    tx.append(["put", key, str(rng.randrange(1000))])
                    state[key] = tx[-1][-1]
            with Vault(self.path, True) as db:
                db.batch(tx)
            with Vault(self.path) as db:
                self.assertEqual(db.generation, epoch + 1)
                self.assertEqual(list(db.scan()), sorted(state.items()))
                for key in rng.sample(keys, 15):
                    self.assertEqual(db.get(key), state.get(key))
                for _ in range(6):
                    low, high = rng.sample(keys, 2)
                    self.assertEqual(list(db.scan(low, high)),
                                     sorted((k, v) for k, v in state.items() if low <= k < high))
                if epoch > 5:
                    self.assertGreaterEqual(db.check()["slots"][db.generation % 2]["height"], 3)

    def test_path_copy_and_root_collapse(self):
        with Vault(self.path, True) as db:
            db.batch([["put", f"k{i:04}", "old"] for i in range(200)])
            first = db.check()
            height = first["slots"][1]["height"]
            db.batch([["put", "k0082", "new"]])
            self.assertEqual(db.check()["file_pages"] - first["file_pages"], height)
            db.batch([["del", f"k{i:04}"] for i in range(200)])
            self.assertEqual(list(db.scan()), [])
            self.assertEqual(db.check()["slots"][1]["height"], 0)
            db.batch([["put", "x", ""], ["del", "missing"]])
            self.assertEqual(db.get("x"), "")

    def test_root_collapse_follows_previously_flushed_children(self):
        for ops in (
            [["put", f"K{i:03}", "v"] for i in range(200)],
            [["del", f"K{i:03}"] for i in range(1, 64)],
            [["del", f"K{i:03}"] for i in range(64, 200)],
        ):
            with Vault(self.path, True) as db:
                db.batch(ops)
        with Vault(self.path) as db:
            top = db.check()["slots"][db.generation % 2]
            self.assertEqual(list(db.scan()), [("K000", "v")])
            self.assertEqual((top["height"], top["reachable_pages"]), (1, 1))

    def test_invalid_input_rolls_back_and_noop_publishes_a_generation(self):
        with Vault(self.path, True) as db:
            for invalid in [["x"], ["put", "", "v"], ["put", "k", "x" * 321],
                            ["del", "雨" * 41], ["put", "k", 2], ["del", 3]]:
                with self.assertRaises(ValueError):
                    db.batch([["put", "x", "ok"], invalid])
            self.assertEqual(db.generation, 0)
            self.assertEqual(self.path.stat().st_size, PAGE * 2)
            db.batch([["put", "雨" * 40, "x" * 320], ["del", "雨" * 40]])
            self.assertEqual(db.generation, 1)
            self.assertEqual(db.count, 0)

    def test_bad_new_data_selects_old_root_and_future_commits_work(self):
        with Vault(self.path, True) as db:
            db.batch([["put", "a", "before"]])
            address = db.batch([["put", "a", "after"]])["root"]
            write_at(db.fd, b"!", address * PAGE + 1)
        with Vault(self.path, True) as db:
            self.assertEqual((db.generation, db.get("a")), (1, "before"))
            self.assertFalse(db.slots[0]["valid"])
            db.batch([["put", "b", "new"]])
        with Vault(self.path) as db:
            self.assertEqual(list(db.scan()), [("a", "before"), ("b", "new")])

    def test_structurally_bad_checksummed_fence_detected(self):
        with Vault(self.path, True) as db:
            db.batch([["put", f"{i:02}", str(i)] for i in range(20)])
            address = db.root
            leaf, items = decode_node(os.pread(db.fd, PAGE, address * PAGE), address)
            self.assertFalse(leaf)
            changed = [(b"!!", items[0][1]), *items[1:]]
            write_at(db.fd, encode_node(address, False, changed), address * PAGE)
        with Vault(self.path) as db:
            self.assertEqual(db.generation, 0)
            self.assertIn("bad fence", db.slots[1]["reason"])

    def test_corrupt_dual_roots_fail_closed(self):
        with Vault(self.path, True) as db:
            db.batch([["put", "k", "v"]])
            for slot in (0, 1):
                write_at(db.fd, b"!", slot * PAGE)
        with self.assertRaises(Corrupt):
            Vault(self.path)

    def test_unaligned_partial_tail(self):
        with Vault(self.path, True) as db:
            write_at(db.fd, b"junk" * 37, 2 * PAGE)
        with Vault(self.path, True) as db:
            self.assertEqual(db.check()["trailing_bytes"], 148)
            self.assertEqual(db.batch([["put", "k", "v"]])["root"], 3)
        with Vault(self.path) as db:
            self.assertEqual(db.get("k"), "v")

    def test_sync_error_poison_reopen(self):
        real_sync = os.fsync
        for fail in (1, 2):
            calls = 0

            def sync(fd):
                nonlocal calls
                calls += 1
                if calls == fail:
                    raise OSError("injected fsync failure")
                real_sync(fd)

            with Vault(self.path, True) as db:
                with patch.object(os, "fsync", sync), self.assertRaises(OSError):
                    db.batch([["put", "x", str(fail)]])
                self.assertIsNone(db.fd)
                with self.assertRaises(ValueError):
                    db.batch([])
            with Vault(self.path) as db:
                self.assertEqual(db.get("x"), None if fail == 1 else "2")

    def test_locks_and_exclusive_init(self):
        with self.assertRaises(FileExistsError):
            create(self.path)
        with Vault(self.path), Vault(self.path):
            with self.assertRaises(BlockingIOError):
                Vault(self.path, writable=True)
        with Vault(self.path, writable=True):
            with self.assertRaises(BlockingIOError):
                Vault(self.path)
            with self.assertRaises(BlockingIOError):
                Vault(self.path, True)

    def test_cli(self):
        def cmd(*args, stdin=None):
            return subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("vault.py")),
                                   str(self.path), *args], text=True, input=stdin, capture_output=True)
        self.assertEqual(cmd("batch", stdin='[["put","m","day"],["put","n","night"]]').returncode, 0)
        self.assertEqual(json.loads(cmd("scan", "--start", "m", "--stop", "n").stdout), [["m", "day"]])
        self.assertEqual(json.loads(cmd("get", "n").stdout), "night")
        self.assertIsNone(json.loads(cmd("get", "nope").stdout))
        self.assertEqual(json.loads(cmd("check").stdout)["keys"], 2)
        self.assertNotEqual(cmd("batch", stdin='[["oops"]]').returncode, 0)


if __name__ == "__main__":
    unittest.main()
