import errno
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import compaction
from compaction import compact
from engine import Vault, create
from format_pages import Corrupt, PAGE, decode_node, encode_node, write_at


class CompactTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.source, self.target = self.folder / "source.pv", self.folder / "target.pv"
        create(self.source)

    def test_empty_and_shared_roots(self):
        with Vault(self.source) as db:
            report = compact(db, self.target)
            self.assertEqual(report["copied_data_pages"], 0)
            self.assertEqual(report["destination_bytes"], 2 * PAGE)
        with Vault(self.source, True) as db:
            db.batch([["put", f"k{i:02}", "value"] for i in range(60)])
            db.batch([])
        with Vault(self.source) as db:
            expected = db.slots[1]["reachable_pages"]
            report = compact(db, self.folder / "two.pv")
            self.assertEqual(report["copied_data_pages"], expected)
            self.assertEqual(report["destination_bytes"], (2 + expected) * PAGE)
            self.assertEqual([r["generation"] for r in report["verified_generations"]], [1, 2])
        with Vault(self.folder / "two.pv") as db:
            self.assertEqual(db.slots[0]["root"], db.slots[1]["root"])

    def test_selected_recovered_view_and_incomplete_tail(self):
        with Vault(self.source, True) as db:
            db.batch([["put", "k", "v1"]])
            db.batch([["put", "k", "v2"]])
            write_at(db.fd, b"!", db.root * PAGE)
            write_at(db.fd, b"orphan", os.fstat(db.fd).st_size)
        with Vault(self.source) as db:
            report = compact(db, self.target)
            self.assertEqual(len(report["verified_generations"]), 1)
            self.assertEqual(report["source_bytes"] % PAGE, 6)
        with Vault(self.target) as db:
            self.assertEqual((db.generation, db.get("k")), (1, "v1"))
            self.assertEqual(db.check()["trailing_bytes"], 0)
            self.assertFalse(db.slots[0]["valid"])

    def test_same_name_link_collision_and_lock(self):
        with Vault(self.source) as db:
            before = self.source.read_bytes()
            with self.assertRaises(FileExistsError):
                compact(db, self.source)
            alias = self.folder / "alias"
            os.link(self.source, alias)
            with self.assertRaises(FileExistsError):
                compact(db, alias)

            def race(event):
                if event == "verified":
                    with self.assertRaises(BlockingIOError):
                        Vault(self.source, True)
                    self.target.write_bytes(b"other process won")

            with self.assertRaises(FileExistsError):
                compact(db, self.target, race)
            self.assertEqual(self.target.read_bytes(), b"other process won")
            self.assertEqual(self.source.read_bytes(), before)
            self.assertFalse(list(self.folder.glob(".page-vault-compact-*")))

    def test_io_errors_and_publication_boundary(self):
        with Vault(self.source, True) as db:
            db.batch([["put", "item", "7"]])
        before = self.source.read_bytes()
        disk_full = OSError(errno.ENOSPC, "simulated device full")
        with Vault(self.source) as db:
            for call in ("write_at", "os.fsync"):
                with patch(f"compaction.{call}", side_effect=disk_full), self.assertRaises(OSError):
                    compact(db, self.target)
                self.assertFalse(self.target.exists())
            with patch.object(compaction, "sync_directory", side_effect=disk_full):
                with self.assertRaisesRegex(OSError, "name durability is unknown"):
                    compact(db, self.target)
        with Vault(self.target) as db:
            self.assertEqual(db.get("item"), "7")
        self.assertEqual(self.source.read_bytes(), before)
        self.assertFalse(list(self.folder.glob(".page-vault-compact-*")))

    def test_rejects_structurally_valid_but_different_staged_value(self):
        with Vault(self.source, True) as db:
            db.batch([["put", "item", "7"]])
        original = self.source.read_bytes()

        def alter(event):
            if event == "file-synced":
                stage, = self.folder.glob(".page-vault-compact-*")
                with stage.open("r+b") as file:
                    file.seek(2 * PAGE)
                    leaf, rows = decode_node(file.read(PAGE), 2)
                    file.seek(2 * PAGE)
                    file.write(encode_node(2, leaf, [(rows[0][0], b"8")]))

        with Vault(self.source) as db, self.assertRaisesRegex(Corrupt, "data differs"):
            compact(db, self.target, alter)
        self.assertFalse(self.target.exists())
        self.assertEqual(self.source.read_bytes(), original)
