import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from accession import IntakeError, query, receive, settle
from demo import HERE, SAMPLES


def v1_fixture(db_path):
    """Restore the V1 layout and actual pre-upgrade receipt values from the frozen demo."""
    events = json.loads((HERE / "evidence/demo-result.json").read_text())[-1]["result"]["events"]
    with sqlite3.connect(db_path) as db:
        db.execute("""CREATE TABLE receipt (
            id INTEGER PRIMARY KEY, utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            sender TEXT NOT NULL, group_id TEXT NOT NULL, ordinal INTEGER NOT NULL,
            total INTEGER, external TEXT, fingerprint TEXT NOT NULL, files INTEGER NOT NULL,
            octets INTEGER NOT NULL, decision TEXT NOT NULL, reason TEXT NOT NULL)""")
        db.execute("CREATE INDEX receipt_group ON receipt(sender, group_id, id)")
        db.execute("PRAGMA application_id = 0x42505254")  # ASCII BPRT
        db.execute("PRAGMA user_version=1")
        for event in events:
            event = dict(event, reason=json.dumps(event["reason"]))
            db.execute(f"INSERT INTO receipt({','.join(event)}) VALUES({','.join(':'+k for k in event)})", event)


class SettlementTest(unittest.TestCase):
    sender = "Field Survey Office"
    group = "FIELD-84"
    operator = "collections-desk"
    reason = "Depositor confirmed original copy, case FN-141"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.ledger = self.work / "intake.sqlite"
        v1_fixture(self.ledger)

    def decide(self, target=4, **kwargs):
        args = dict(sender=self.sender, group=self.group, receipt_id=target, operator=self.operator, reason=self.reason)
        return settle(self.ledger, **dict(args, **kwargs))

    def columns(self):
        with sqlite3.connect(self.ledger) as db:
            return db.execute("SELECT * FROM receipt ORDER BY id").fetchall()

    def schema_version(self):
        with sqlite3.connect(self.ledger) as db:
            return db.execute("PRAGMA user_version").fetchone()[0]

    def test_v1_readonly_then_migration_preserves_the_four_receipts(self):
        original = self.columns()
        old = query(self.ledger, self.sender, self.group, True)
        self.assertEqual(self.schema_version(), 1)
        self.assertEqual(old["unresolved_conflict_receipts"], [4])
        result = self.decide()
        self.assertEqual(self.schema_version(), 2)
        self.assertEqual(result["status"]["state"], "complete")
        self.assertEqual(self.columns(), original)
        new = query(self.ledger, self.sender, self.group, True)
        self.assertEqual(new["events"], old["events"])
        self.assertEqual((new["settled_conflict_receipts"], new["unresolved_conflict_receipts"]), ([4], []))
        self.assertEqual(new["settlements"][0]["reason"], self.reason)
        self.assertEqual(new["settlements"][0]["operator"], self.operator)

    def test_migration_is_rolled_back_on_bad_scope_or_target(self):
        for overrides in ({"sender": "other"}, {"group": "other"}, {"receipt_id": 3}):
            with self.subTest(overrides=overrides), self.assertRaises(IntakeError):
                self.decide(**overrides)
            self.assertEqual(self.schema_version(), 1)
        for overrides in ({"reason": " "}, {"operator": "\n"}, {"receipt_id": 2**64}):
            with self.subTest(overrides=overrides), self.assertRaises(IntakeError):
                self.decide(**overrides)
        with self.assertRaises(sqlite3.Error):
            settle(self.work / "absent", self.sender, self.group, 4, self.operator, self.reason)
        self.assertFalse((self.work / "absent").exists())

    def test_old_ledger_upgrades_on_next_intake(self):
        result = receive(self.ledger, self.sender, SAMPLES / "field-notes-02")
        self.assertEqual(result["status"]["unresolved_conflict_receipts"], [4])
        self.assertEqual(result["receipt"], 5)
        self.assertEqual(self.schema_version(), 2)

    def test_identical_decisions_idempotent_but_different_rationale_rejected(self):
        first = self.decide()
        again = self.decide()
        self.assertEqual(again["settlement"], first["settlement"])
        self.assertEqual(again["outcome"], "already_settled")
        with self.assertRaisesRegex(IntakeError, "already settled"):
            self.decide(reason="alternate decision")
        self.assertEqual(len(query(self.ledger, self.sender, self.group, True)["settlements"]), 1)

    def test_new_conflict_needs_separate_review(self):
        self.decide()
        bag = shutil.copytree(SAMPLES / "field-notes-01", self.work / "contradiction")
        (bag / "tagmanifest-sha256.txt").unlink()
        info = bag / "bag-info.txt"
        info.write_text(info.read_text().replace("DEPOSIT-17", "different"))
        again = receive(self.ledger, self.sender, bag)
        self.assertEqual(again["status"]["state"], "needs_review")
        self.assertEqual(again["status"]["unresolved_conflict_receipts"], [5])
        self.assertEqual(again["status"]["settled_conflict_receipts"], [4])

    def test_review_does_not_fill_absent_ordinals(self):
        bag = shutil.copytree(SAMPLES / "field-notes-01", self.work / "new")
        receive(self.ledger, "second-sender", bag)
        (bag / "tagmanifest-sha256.txt").unlink()
        info = bag / "bag-info.txt"
        info.write_text(info.read_text().replace("DEPOSIT-17", "incorrect"))
        conflict = receive(self.ledger, "second-sender", bag)
        held = self.decide(conflict["receipt"], sender="second-sender")
        self.assertEqual(held["status"]["state"], "incomplete")
        self.assertEqual(held["status"]["missing_ranges"], [[2, 2]])

    def test_transaction_failure_keeps_unresolved(self):
        receive(self.ledger, self.sender, SAMPLES / "field-notes-02")
        before = query(self.ledger, self.sender, self.group, True)
        with sqlite3.connect(self.ledger) as db:
            db.execute("""CREATE TRIGGER interrupt_settlement AFTER INSERT ON settlement
                       BEGIN SELECT RAISE(ABORT, 'write interrupted'); END""")
        with self.assertRaisesRegex(sqlite3.Error, "write interrupted"):
            self.decide()
        self.assertEqual(query(self.ledger, self.sender, self.group, True), before)

    def test_parallel_processes_settle_once(self):
        args = [sys.executable, "-B", str(HERE / "accession.py"), "--ledger", str(self.ledger),
                "--sender", self.sender, "settle", self.group, "4", "--operator", self.operator,
                "--reason", self.reason]
        def one(_):
            return json.loads(subprocess.check_output(args, text=True))["outcome"]
        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = sorted(pool.map(one, range(4)))
        self.assertEqual(outcomes, ["already_settled"] * 3 + ["settled"])
        self.assertEqual(len(query(self.ledger, self.sender, self.group, True)["settlements"]), 1)

    def test_schema_prevents_editing_accepted_receipts_or_decisions(self):
        self.decide()
        with sqlite3.connect(self.ledger) as db:
            for sql in ("DELETE FROM receipt", "UPDATE receipt SET reason='edited'",
                        "DELETE FROM settlement", "UPDATE settlement SET operator='another'"):
                with self.subTest(sql=sql), self.assertRaisesRegex(sqlite3.Error, "append-only"):
                    db.execute(sql)


if __name__ == "__main__":
    unittest.main()
