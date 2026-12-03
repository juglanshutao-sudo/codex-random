import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from accession import IntakeError, export_group, inventory, receive, settle
from demo import SAMPLES
from operations_demo import run
from test_settlement import v1_fixture


class OperationsTest(unittest.TestCase):
    sender = "Field Survey Office"
    group = "FIELD-84"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.db = self.work / "archive.sqlite"
        v1_fixture(self.db)
        self.out = self.work / "closing.json"

    def export(self):
        return export_group(self.db, self.sender, self.group, self.out)

    def finish(self):
        return settle(self.db, self.sender, self.group, 4, "receiver", "Case 45, wrong accession delivery")

    def test_multi_group_handover_via_cli(self):
        report, closing = self.replay()
        self.assertEqual(report["inventory"]["counts"]["incomplete"], 1)
        self.assertEqual((closing["receipt_count"], closing["last_receipt"], closing["last_settlement"]), (4, 4, 1))

    def replay(self):
        replay = self.work / "replay"
        replay.mkdir()
        return run(replay)

    def test_refuses_held_partial_and_unknown_groups(self):
        with self.assertRaisesRegex(IntakeError, "needs_review"):
            self.export()
        for suffix, n, state in (("a", "01", "incomplete"), ("b", "02", "unknown_total")):
            receive(self.db, suffix, SAMPLES / f"field-notes-{n}")
            with self.assertRaisesRegex(IntakeError, state):
                export_group(self.db, suffix, self.group, self.out)
        self.assertFalse(self.out.exists())

    def test_inventory_readonly_backcompat_filter_and_scope(self):
        groups = inventory(self.db, self.sender)
        self.assertEqual(groups["groups"][0]["unresolved_conflict_receipts"], [4])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)
        self.assertEqual(inventory(self.db, "other")["groups"], [])
        self.finish()
        bag = shutil.copytree(SAMPLES / "field-notes-02", self.work / "second")
        (bag / "tagmanifest-sha256.txt").unlink()
        info = bag / "bag-info.txt"
        info.write_text(info.read_text().replace("FIELD-84", "TIDE").replace("2 of ?", "3 of ?"))
        receive(self.db, self.sender, bag)
        result = inventory(self.db, self.sender, state_filter="unknown_total")
        self.assertEqual(result["counts"], dict(complete=1, incomplete=0, unknown_total=1, needs_review=0))
        self.assertEqual([entry["group"] for entry in result["groups"]], ["TIDE"])
        self.assertEqual(result["groups"][0]["missing_ranges"], [[1, 2]])

    def test_export_has_exact_receipts_snapshot_ids_digest_and_evidence(self):
        self.finish()
        result = self.export()
        data = self.out.read_bytes()
        snapshot = json.loads(data)
        self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual([r["id"] for r in snapshot["events"]], [1, 2, 3, 4])
        self.assertEqual(snapshot["settlements"][0]["decision"], "keep_original")
        self.assertEqual(snapshot["unresolved_conflict_receipts"], [])
        receive(self.db, self.sender, SAMPLES / "field-notes-02")
        self.assertEqual(self.out.read_bytes(), data)
        self.assertEqual(snapshot["last_receipt"], 4)
        self.assertEqual(inventory(self.db, self.sender)["groups"][0]["last_receipt"], 5)

    def test_preexisting_files_links_and_sidecar_names_are_protected(self):
        self.finish()
        self.out.write_bytes(b"original")
        with self.assertRaisesRegex(IntakeError, "already exists"):
            self.export()
        self.assertEqual(self.out.read_bytes(), b"original")
        self.out.unlink()
        outsider = self.work / "absent-target"
        self.out.symlink_to(outsider)
        with self.assertRaisesRegex(IntakeError, "already exists"):
            self.export()
        self.assertFalse(outsider.exists())
        for suffix in ("", "-journal", "-wal", "-shm"):
            with self.subTest(suffix=suffix), self.assertRaisesRegex(IntakeError, "sidecars"):
                export_group(self.db, self.sender, self.group, Path(str(self.db) + suffix))

    def test_publication_failure_or_race_cannot_partially_overwrite(self):
        self.finish()
        with patch.object(os, "link", side_effect=OSError("simulated failed publish")):
            with self.assertRaisesRegex(OSError, "failed publish"):
                self.export()
        self.assertFalse(self.out.exists())
        self.assertEqual(list(self.work.glob(".accession-export-*")), [])
        def attempt(_):
            try:
                self.export()
                return "published"
            except IntakeError:
                return "refused"
        with ThreadPoolExecutor(max_workers=4) as pool:
            states = list(pool.map(attempt, range(4)))
        self.assertEqual(states.count("published"), 1)
        self.assertEqual(json.loads(self.out.read_text())["state"], "complete")


if __name__ == "__main__":
    unittest.main()
