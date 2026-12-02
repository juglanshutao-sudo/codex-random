import itertools
import unittest

from experiment import scenario
from shelf import parse, solve


def full_enumeration(data):
    """Enumerate all integer draws, including each non-FEFO split. No solver helpers."""
    lots = data["lots"]
    outcomes = set()

    def visit(index, stock, missed):
        if index == len(data["orders"]):
            outcomes.add((missed, sum(stock)))
            return
        order = data["orders"][index]
        visit(index + 1, stock, missed + 1)
        bounds = []
        for current, lot in zip(stock, lots):
            valid = (lot["arrival"] <= order["day"] < lot["expiry"]
                     and order["day"] + order["life"] <= lot["expiry"])
            bounds.append(range(min(current, order["qty"]) + 1) if valid else (0,))
        for draw in itertools.product(*bounds):
            if sum(draw) == order["qty"]:
                visit(index + 1, tuple(s-u for s, u in zip(stock, draw)), missed)
    visit(0, tuple(lot["qty"] for lot in lots), 0)
    return {p for p in outcomes if not any(q != p and q[0] <= p[0] and q[1] <= p[1] for q in outcomes)}


class ResearchTests(unittest.TestCase):
    def test_independent_allocation_oracle(self):
        for seed, ample, strict in itertools.product(range(12), (False, True), (False, True)):
            data = scenario(seed, ample, strict)
            result = solve(data)
            points = {(r["missed_orders"], r["expired_units"]) for r in result["frontier"]}
            self.assertEqual(full_enumeration(data), points, (seed, ample, strict))
            for path in [*result["frontier"], result["reserve_1"], result["fefo"]]:
                stock = {lot["id"]:lot["qty"] for lot in data["lots"]}
                for order, event in zip(data["orders"], path["orders"]):
                    self.assertEqual(sum(event["from"].values()), order["qty"] if event["accepted"] else 0)
                    for lot in data["lots"]:
                        count = event["from"].get(lot["id"],0)
                        if count:
                            self.assertLessEqual(lot["arrival"], order["day"])
                            self.assertGreater(lot["expiry"], order["day"])
                            self.assertGreaterEqual(lot["expiry"]-order["day"], order["life"])
                            stock[lot["id"]] -= count
                            self.assertGreaterEqual(stock[lot["id"]],0)
                self.assertEqual(stock, path["expired_by_lot"])
                self.assertEqual(sum(stock.values()), path["expired_units"])

    def test_expiry_day_and_first_eligible_day(self):
        data = {"lots":[{"id":"lot","arrival":1,"expiry":2,"qty":3}],
                "orders":[{"id":str(i),"day":i,"qty":1,"life":0} for i in range(3)]}
        self.assertEqual([False,True,False], [o["accepted"] for o in solve(data)["fefo"]["orders"]])

    def test_invalid_types_ordering_and_ids(self):
        data = scenario(0,False,False)
        data["lots"][0]["qty"] = True
        with self.assertRaises(ValueError):
            parse(data)
        data = scenario(0,False,False)
        data["orders"].reverse()
        with self.assertRaises(ValueError):
            parse(data)
        data = scenario(0,False,False)
        data["lots"][1]["id"] = data["lots"][0]["id"]
        with self.assertRaises(ValueError):
            parse(data)

    def test_empty(self):
        self.assertEqual(solve({"lots":[],"orders":[]})["frontier"][0]["expired_units"],0)


if __name__ == "__main__":
    unittest.main()
