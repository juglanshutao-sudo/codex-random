"""Frozen receipts, close retries, V2 migration and per-shift reprints."""
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from desk import ROOT
from ledger import Ledger
from replay import replay


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"club.sqlite"

    def export(self, shift, fmt="html", db=None):
        return subprocess.check_output([sys.executable, "-B", str(ROOT/"desk.py"),
            "--db", str(db or self.db), "--shift", str(shift), "--export", fmt])

    def test_reprint_after_delivery_and_restart(self):
        book=Ledger(self.db, ROOT/"layout.json")
        book.event("s1", "open", 1, 0)
        book.event("p", "pick", 1, 0, "CP 8027")
        book.event("v", "next", 1, 0)
        book.event("c1", "close", 1, 1)
        original=self.export(1)
        book.event("s2", "open", 2, 0)
        book.event("w", "next", 2, 0)
        book.event("d", "drop", 2, 1, "CP 8027")
        book.event("c2", "close", 2, 1)
        self.assertEqual(original, self.export(1))
        data=[json.loads(self.export(n, "json")) for n in [1,2]]
        self.assertNotEqual(data[0]["number"],data[1]["number"])
        cp1, cp2=[next(c for c in r["cars"] if c["id"]=="CP 8027") for r in data]
        self.assertEqual((cp1["station"],cp1["track"],cp1["face"]), ("谷仓",None,4))
        self.assertEqual((cp2["station"],cp2["track"],cp2["face"]), ("海港","海港码头",1))
        self.assertEqual(data[0]["consist"], {"count":1,"length":42})

    def test_concurrent_close_one_receipt_then_stale_rejected(self):
        book=Ledger(self.db, ROOT/"layout.json")
        with self.assertRaises(ValueError):
            book.handoff(1)
        book.event("s", "open", 1, 0)
        with ThreadPoolExecutor(6) as pool:
            answers=list(pool.map(lambda n: book.event("end","close",1,0), range(10)))
        self.assertEqual(sum("（已登记）" not in a for a in answers),1)
        with self.assertRaises(ValueError):
            book.event("different", "close", 1, 0)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM handoffs").fetchone()[0],1)

    def test_upgrade_v2_and_continue(self):
        replay(self.db)
        old=Path(self.tmp.name)/"v2.sqlite"
        # Make the genuine V2 schema from its two tables, including event tokens.
        with sqlite3.connect(self.db) as source, sqlite3.connect(old) as prior:
            for table in ("ledger", "events"):
                schema=source.execute("SELECT sql FROM sqlite_master WHERE name=?",(table,)).fetchone()[0]
                prior.execute(schema)
                for row in source.execute("SELECT * FROM "+table):
                    prior.execute("INSERT INTO "+table+" VALUES("+",".join("?" for _ in row)+")",row)
        first=json.loads(self.export(1,"json",old))
        self.assertEqual(first["source"],"legacy")
        self.assertNotIn("consist",first)
        self.assertEqual(set(c["id"] for c in first["cars"]),{"CP 8027","SL 4102"})
        cp=next(c for c in first["cars"] if c["id"]=="CP 8027")
        self.assertEqual(cp,dict(id="CP 8027", track=None, station="谷仓",face=4))
        self.assertIn("旧班簿未保存",self.export(1,db=old).decode())
        old_book=Ledger(old,ROOT/"layout.json")
        self.assertIn("（已登记）",old_book.event("结2","close",2,1))
        old_book.event("new-close", "close", 3, 0)
        self.assertEqual(old_book.handoff(3)["source"],"snapshot")
        self.assertEqual(first, old_book.handoff(1))


if __name__=="__main__":
    unittest.main(verbosity=2)
