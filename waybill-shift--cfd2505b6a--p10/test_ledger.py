"""Regression cases for incomplete station work, corrupt inputs and concurrent retries."""
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from desk import ROOT
from ledger import Ledger, load_layout
from replay import replay


class Cases(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"run.sqlite"
        self.spec=json.loads((ROOT/"layout.json").read_text())

    def make(self):
        file=Path(self.tmp.name)/"layout.json"
        file.write_text(json.dumps(self.spec))
        return Ledger(self.db,file)

    def test_two_shifts_process_restart_and_fourth_face(self):
        replay(self.db)

    def test_no_pick_blocks_delivery_and_state_survives(self):
        db=self.make()
        db.event("s","open",1,0)
        db.event("n","next",1,0)
        before=db.state()
        with self.assertRaisesRegex(ValueError,"尚未登记取车"):
            db.event("bad","drop",1,1,"SL 4102")
        self.assertEqual(db.state(),before)
        db.event("z","close",1,1)
        self.assertEqual(db.state()["layout"]["cars"][0]["face"],1)
        with self.assertRaisesRegex(ValueError,"班号"):
            db.event("old","open",1,0)

    def test_concurrent_receipts(self):
        db=self.make()
        db.event("s","open",1,0)
        with ThreadPoolExecutor(max_workers=6) as pool:
            outcomes=list(pool.map(lambda _:db.event("x","pick",1,0,"SL 4102"),range(8)))
        self.assertEqual(sum("（已登记）" not in o for o in outcomes),1)
        self.assertEqual(len(db.state()["run"]["receipts"]),1)
        with self.assertRaisesRegex(ValueError,"内容不同"):
            db.event("x","pick",1,0,"CP 8027")

    def test_actual_length_after_missed_drop(self):
        self.spec["cars"][-1]["track"]="谷仓料斗线"
        self.spec["tracks"]["谷仓料斗线"]["types"].append("棚车")
        db=self.make()
        db.event("s","open",1,0)
        db.event("a","pick",1,0,"SL 4102")
        db.event("b","pick",1,0,"CP 8027")
        db.event("c","next",1,0)
        with self.assertRaisesRegex(ValueError,"实际列长不足"):
            db.event("d","pick",1,1,"GT 522")
        db.event("e","drop",1,1,"SL 4102")
        db.event("d","pick",1,1,"GT 522")
        self.assertEqual(db.state()["layout"]["cars"][-1]["track"],None)

    def test_missed_setout_can_be_delivered_at_next_shift_origin(self):
        db=self.make()
        db.event("s","open",1,0)
        db.event("a","pick",1,0,"SL 4102")
        db.event("n","next",1,0)
        db.event("z","close",1,1)
        db.event("two","open",2,0,"",-1)
        plan=db.state()["run"]
        self.assertEqual(plan["jobs"][0][:3],[0,"drop","SL 4102"])
        db.event("late","drop",2,0,"SL 4102")
        self.assertEqual(db.state()["layout"]["cars"][0]["track"],"谷仓装卸台")

    def test_initial_track_overfull_is_rejected(self):
        self.spec["tracks"]["松岭编组线"]["capacity"]=100
        with self.assertRaisesRegex(ValueError,"超长"):
            load_layout(self.spec)

    def test_empty_roster_and_invalid_face(self):
        car=self.spec["cars"][0]
        car["face"]=0
        with self.assertRaisesRegex(ValueError,"四面运单"):
            load_layout(self.spec)
        self.spec["cars"]=[]
        db=self.make()
        db.event("s","open",1,0)
        self.assertEqual(db.state()["run"]["jobs"],[])


if __name__=="__main__":
    unittest.main(verbosity=2)
