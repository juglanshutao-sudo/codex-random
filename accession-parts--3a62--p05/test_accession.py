import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from accession import query, receive
from bagcheck import IntakeError, MAX_PART, verify
from demo import HERE, SAMPLES, run


class IntakeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.ledger = self.work / "ledger.sqlite"
        self.bag = shutil.copytree(SAMPLES / "field-notes-02", self.work / "bag")
        (self.bag / "tagmanifest-sha256.txt").unlink()
        self.manifest = self.bag / "manifest-sha256.txt"
        self.payload = self.bag / "data/Reading notes.txt"

    def put(self, bag=None):
        return receive(self.ledger, "survey", bag or self.bag)

    def history(self):
        return query(self.ledger, "survey", "FIELD-84", True)

    def set_count(self, count, external="DEPOSIT-17"):
        info = f"Bag-Group-Identifier: FIELD-84\nBag-Count: {count}\n"
        if external is not None:
            info += f"External-Identifier: {external}\n"
        (self.bag / "bag-info.txt").write_text(info)

    def test_demo_subprocesses(self):
        steps = run(self.work)
        self.assertEqual([step["exit"] for step in steps], [0, 0, 2, 0, 3, 0])

    def test_retransmit_with_known_total_and_progressive_identifier(self):
        self.set_count("2 of ?", None)
        self.put()
        self.set_count("2 of 2", "D")
        event = self.put()
        self.assertEqual(event["decision"], "retransmission")
        self.assertEqual(event["status"]["total"], 2)
        self.assertEqual(event["status"]["received"][0]["external"], "D")

    def test_conflicting_smaller_total_keeps_unknown(self):
        self.put()
        self.set_count("1 of 1")
        result = self.put()
        self.assertEqual(result["reason"], ["declared_total_below_received_ordinal"])
        self.assertIsNone(result["status"]["total"])
        self.assertEqual(result["status"]["missing_ranges"], [[1, 1]])

    def test_ordinal_past_known_total_and_disagreeing_declaration(self):
        self.put(SAMPLES / "field-notes-01")
        self.set_count("3 of 4")
        result = self.put()
        self.assertEqual(result["reason"], ["declared_total_disagrees", "ordinal_above_known_total"])
        self.assertEqual(result["status"]["total"], 2)

    def test_payload_conflict_preserves_old_evidence(self):
        first = self.put()
        self.payload.write_bytes(b"changed")
        checksum = hashlib.sha256(b"changed").hexdigest()
        self.manifest.write_text(f"{checksum}  data/Reading notes.txt\n")
        result = self.put()
        self.assertIn("ordinal_payload_changed", result["reason"])
        self.assertEqual(result["status"]["received"][0]["fingerprint"], first["part"]["fingerprint"])
        self.assertEqual(len(self.history()["events"]), 2)

    def test_corrupt_or_unlisted_leaves_ledger_as_was(self):
        self.put()
        old = self.history()
        (self.bag / "data/extra").touch()
        with self.assertRaisesRegex(IntakeError, "unlisted"):
            self.put()
        (self.bag / "data/extra").unlink()
        self.payload.write_bytes(b"invalid")
        with self.assertRaisesRegex(IntakeError, "mismatch"):
            self.put()
        self.assertEqual(self.history(), old)

    def test_first_invalid_never_creates_ledger(self):
        self.set_count("3 of 2")
        with self.assertRaises(IntakeError):
            self.put()
        self.assertFalse(self.ledger.exists())
        with self.assertRaises(sqlite3.Error):
            self.history()
        self.assertFalse(self.ledger.exists())

    def test_unsafe_or_duplicate_entries(self):
        digest = "0" * 64
        for name in ("../outside", "/etc/passwd", "data/a/../b", "data//x", "data/%2Fescape", "data/a\\b"):
            with self.subTest(name=name):
                self.manifest.write_text(f"{digest}  {name}\n")
                with self.assertRaises(IntakeError):
                    self.put()
        self.manifest.write_text(f"{digest}  data/x\n" * 2)
        with self.assertRaisesRegex(IntakeError, "duplicate"):
            self.put()

    def test_symlinks_fifo_and_external_directories(self):
        outsider = self.work / "outside"
        outsider.mkdir()
        (outsider / "private").write_text("outside")
        for destination in (outsider, outsider / "private"):
            trap = self.bag / "data/linked"
            trap.symlink_to(destination)
            with self.assertRaisesRegex(IntakeError, "link or special"):
                self.put()
            trap.unlink()
        os.mkfifo(self.bag / "namedpipe")
        with self.assertRaisesRegex(IntakeError, "special"):
            self.put()

    def test_tag_manifest_validation_and_unknown_algorithm(self):
        bag = shutil.copytree(SAMPLES / "field-notes-01", self.work / "tags")
        info = bag / "bag-info.txt"
        info.write_text(info.read_text().replace("DEPOSIT-17", "DEPOSIT-18"))
        with self.assertRaisesRegex(IntakeError, "mismatch"):
            self.put(bag)
        (bag / "tagmanifest-sha256.txt").write_text("")
        with self.assertRaisesRegex(IntakeError, "coverage"):
            self.put(bag)
        self.manifest.rename(self.bag / "manifest-md5.txt")
        with self.assertRaisesRegex(IntakeError, "unsupported"):
            self.put()

    def test_all_manifests_independent_content_address(self):
        first = self.put()
        new = self.bag / "manifest-sha512.txt"
        new.write_text(f"{hashlib.sha512(self.payload.read_bytes()).hexdigest().upper()}\tdata/Reading notes.txt\n")
        self.assertEqual(self.put()["decision"], "retransmission")
        new.write_text("0" * 128 + "  data/Reading notes.txt\n")
        with self.assertRaisesRegex(IntakeError, "sha512 mismatch"):
            self.put()
        new.write_text("")
        with self.assertRaisesRegex(IntakeError, "unlisted"):
            self.put()
        new.unlink()
        self.assertEqual(verify(self.bag).fingerprint, first["part"]["fingerprint"])

    def test_compact_gaps_and_sender_isolation(self):
        self.set_count(f"{MAX_PART} of {MAX_PART}")
        self.assertEqual(self.put()["status"]["missing_ranges"], [[1, MAX_PART - 1]])
        another = receive(self.ledger, "other", SAMPLES / "field-notes-01")
        self.assertEqual(another["status"]["received"][0]["ordinal"], 1)
        self.assertEqual(self.history()["receipt_count"], 1)

    def test_percent_encoding_and_oxum(self):
        name = "literal %0A and\nnewline"
        self.payload.rename(self.bag / "data" / name)
        self.manifest.write_text(self.manifest.read_text().replace("Reading notes.txt", "literal %250A and%0Anewline"))
        self.put()
        info = self.bag / "bag-info.txt"
        info.write_text(info.read_text() + "Payload-Oxum: 0.0\n")
        with self.assertRaisesRegex(IntakeError, "Oxum"):
            self.put()

    def test_concurrent_cli_receipts(self):
        def run_once(_):
            return subprocess.check_output([sys.executable, "-B", str(HERE / "accession.py"),
                                           "--ledger", str(self.ledger), "--sender", "survey",
                                           "receive", str(self.bag)], text=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            decisions = [json.loads(raw)["decision"] for raw in pool.map(run_once, range(4))]
        self.assertEqual(sorted(decisions), ["accepted", "retransmission", "retransmission", "retransmission"])
        self.assertEqual(self.history()["receipt_count"], 4)

    def test_write_failure_rolls_back(self):
        self.put()
        with sqlite3.connect(self.ledger) as db:
            db.execute("""CREATE TRIGGER interrupted AFTER INSERT ON receipt
                       BEGIN SELECT RAISE(ABORT, 'write interrupted'); END""")
        before = self.history()
        with self.assertRaisesRegex(sqlite3.Error, "interrupted"):
            self.put()
        self.assertEqual(self.history(), before)

    def test_unknown_database_not_overwritten(self):
        with sqlite3.connect(self.ledger) as db:
            db.execute("CREATE TABLE unrelated (id INTEGER)")
        with self.assertRaisesRegex(IntakeError, "unrecognized"):
            self.put()
        with sqlite3.connect(self.ledger) as db:
            self.assertEqual(db.execute("SELECT name FROM sqlite_master").fetchall(), [("unrelated",)])

    def test_case_insensitive_and_ambiguous_metadata(self):
        info = self.bag / "bag-info.txt"
        info.write_text(info.read_text().lower().replace("field-84", "FIELD-84"))
        self.put()
        info.write_text(info.read_text() + "Bag-Count: 1 of 1\n")
        with self.assertRaisesRegex(IntakeError, "ambiguous"):
            self.put()


if __name__ == "__main__":
    unittest.main()
