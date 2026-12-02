import json
import subprocess
import sys
import unittest

import splits
from test_splits import HERE, NS, mutate_runner, report

FIRST = "C1/P3/R1"   # Inez
SECOND = "C1/P1/R1"  # Asha


class DuelTests(unittest.TestCase):
    def test_known_shared_intervals_and_no_per_leg_imputation(self):
        d = splits.duel(report(), FIRST, SECOND)
        self.assertEqual([(x["from_index"],x["to_index"],x["course_legs"],x["first_seconds"],
                           x["second_seconds"],x["first_minus_second_seconds"],x["attribution"])
                          for x in d["intervals"]],
                         [(0,2,2,"145","125","20","interval only"),
                          (2,3,1,"40","45","-5","single leg"),
                          (3,4,1,"90","90","0","single leg"),
                          (4,5,1,"35","40","-5","single leg")])
        self.assertEqual(d["direct_legs"],3)
        self.assertEqual(d["finish_gap_seconds"],"10")
        self.assertEqual(d["last_shared"],"Finish")
        self.assertEqual(d["remaining_legs_after_last_shared"],0)

    def test_swap_reverses_signed_gaps(self):
        d = splits.duel(report(), SECOND, FIRST)
        self.assertEqual([x["first_minus_second_seconds"] for x in d["intervals"]], ["-20","5","0","5"])
        self.assertEqual(d["finish_gap_seconds"], "-10")

    def test_dnf_tail_and_no_finish_difference(self):
        d = splits.duel(report(), "C1/P4/R1", SECOND)
        self.assertEqual(d["last_shared_index"],2)
        self.assertEqual(d["last_shared_gap_seconds"],"5")
        self.assertEqual(d["direct_legs"],2)
        self.assertIsNone(d["finish_gap_seconds"])
        self.assertEqual(d["remaining_legs_after_last_shared"],3)

    def test_equal_endpoint_resolution_is_qualified(self):
        def change(r): r.findall("SplitTime/Time",NS)[1].text = "50"
        d = splits.duel(report(mutate_runner(0,change)), SECOND, "C1/P2/R1")
        row = d["intervals"][1]
        self.assertIsNone(row["first_minus_second_seconds"])
        self.assertEqual(row["attribution"],"below timing resolution")

    def test_no_matched_observations(self):
        def change(r):
            for e in r.findall("SplitTime",NS):
                r.remove(e)
        d = splits.duel(report(mutate_runner(3,change)), "C1/P4/R1", SECOND)
        self.assertEqual(d["intervals"], [])
        self.assertIsNone(d["last_shared_gap_seconds"])
        self.assertEqual(d["remaining_legs_after_last_shared"],5)

    def test_reject_incompatible_ineligible_and_same_runner(self):
        with self.assertRaisesRegex(ValueError, "different runner IDs"):
            splits.duel(report(), FIRST,FIRST)
        for status in ["Disqualified","NotCompeting"]:
            def change(r): r.find("Status",NS).text=status
            with self.assertRaisesRegex(ValueError, "excluded"):
                splits.duel(report(mutate_runner(2,change)), FIRST,SECOND)
        def bad_order(r): r.find("SplitTime/ControlCode",NS).text="wrong"
        with self.assertRaisesRegex(ValueError, "incompatible"):
            splits.duel(report(mutate_runner(2,bad_order)), FIRST,SECOND)

    def test_normal_cli_entry(self):
        cmd=[sys.executable,str(HERE/"splits.py"),str(HERE/"examples/pine-hollow.xml"),"--duel",FIRST,SECOND]
        text=subprocess.check_output(cmd,text=True)
        self.assertIn("Directly comparable legs: 3/5",text)
        self.assertIn("interval only",text)
        data=json.loads(subprocess.check_output(cmd+["--json"],text=True))
        self.assertEqual(data["finish_gap_seconds"], "10")
        self.assertEqual(data["runners"][0]["endpoints"][3]["source"], "SplitTime[4]")
