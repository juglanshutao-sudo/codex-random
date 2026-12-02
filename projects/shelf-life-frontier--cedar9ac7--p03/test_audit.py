import copy
import json
from pathlib import Path
import unittest

from certificate import feasible, verify
from counterfactual import compare
from experiment import scenario
from shelf import parse, solve


class TestAudit(unittest.TestCase):
    def test_forced_fronts_against_flow(self):
        for seed in range(5):
            data = scenario(seed, True, True)
            lots, orders = parse(data)
            index = seed % len(orders)
            result = compare(data, orders[index].id)
            for state, label in [(True, "accept"), (False, "decline")]:
                scores = set()
                for mask in range(1 << len(orders)):
                    if bool(mask & (1 << index)) != state or not feasible(lots, orders, mask):
                        continue
                    used = sum(o.qty for j, o in enumerate(orders) if mask & (1 << j))
                    scores.add((len(orders)-mask.bit_count(), sum(l.qty for l in lots)-used))
                frontier = {p for p in scores if not any(q != p and q[0]<=p[0] and q[1]<=p[1] for q in scores)}
                self.assertEqual(frontier, {(p["missed_orders"],p["expired_units"]) for p in result[label]})
                for path in result[label]:
                    self.assertIs(path["orders"][index]["accepted"], state)

    def test_bad_witnesses_and_missing_front(self):
        data = json.loads(Path(__file__).with_name("demo.json").read_text())
        report = solve(data)
        verify(data, report)
        for mode in ("swap", "phantom", "omit", "false_metric"):
            bad = copy.deepcopy(report)
            if mode == "swap":
                bad["fefo"] = bad["reserve_1"]
            elif mode == "phantom":
                bad["frontier"][0]["orders"][0]["from"]["red"] = 99
            elif mode == "omit":
                bad["frontier"].pop()
            else:
                bad["fefo"]["expired_units"] = False
            with self.assertRaises(ValueError, msg=mode):
                verify(data, bad)
