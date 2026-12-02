import copy
from decimal import Decimal
from itertools import combinations, product
from pathlib import Path
import unittest
import xml.etree.ElementTree as E

import splits

HERE = Path(__file__).parent
DATA = (HERE / "examples/pine-hollow.xml").read_bytes()
NS = splits.NS
TAG = "{" + NS[""] + "}"


def report(data=DATA, controls=None):
    return splits.review(splits.load(data)[1][0], controls)


def by_runner(out, ident, k):
    return [next(e for e in leg["entries"] if e["id"] == ident)[k] for leg in out["legs"]]


def mutate_runner(index, op):
    root = E.fromstring(DATA)
    result = root.findall("ClassResult/PersonResult/Result", NS)[index]
    op(result)
    return E.tostring(root)


class SplitTests(unittest.TestCase):
    def test_hand_scored_field(self):
        out = report()
        expected = [
            (["50","75","45","90","40"], [1,2,2,1,3], ["0","10","5","0","6"]),
            (["55","65","50","90","34"], [3,1,3,1,1], ["5","0","10","0","0"]),
            ([None,None,"40","90","35"], [None,None,1,1,2], [None,None,"0","0","1"]),
            (["50","80",None,None,None], [1,3,None,None,None], ["0","15",None,None,None]),
        ]
        for i, values in enumerate(expected, 1):
            for k, result in zip(["seconds","rank","behind_best_seconds"], values):
                self.assertEqual(by_runner(out, f"C1/P{i}/R1", k), result)
        self.assertEqual([r["known_behind_best_seconds"] for r in out["runners"]], ["21","15","1","15"])
        self.assertEqual([r["complete_behind_best_seconds"] for r in out["runners"]], ["21","15",None,None])

    def test_repeated_code_with_additional_at_same_station(self):
        out = report()
        self.assertEqual([x["to"] for x in out["legs"]], ["31#1","45","31#2","80","Finish"])
        r = out["runners"][2]
        self.assertEqual(r["additional_punches"], [{"source":"SplitTime[3]", "code":"31","seconds_as_written":"160"}])
        self.assertEqual(r["endpoints"][3], {"source":"SplitTime[4]", "seconds":"185","issue":None})

    def test_missing_marker_overrides_supplied_time(self):
        def incorrect(result):
            E.SubElement(result.find("SplitTime", NS), TAG+"Time").text = "2"
        out = report(mutate_runner(2, incorrect))
        self.assertEqual(by_runner(out, "C1/P3/R1", "seconds"), [None,None,"40","90","35"])

    def test_alignment_against_exhaustive_oracle(self):
        # Independently enumerate every ordered assignment on short binary courses.
        for course in product("AB", repeat=4):
            for length in range(1, 5):
                for observed in product("AB", repeat=length):
                    assignments = [p for p in combinations(range(4), length) if tuple(course[i] for i in p) == observed]
                    runner = splits.Runner("p", "p", "MissingPunch", observed,
                        [splits.Point(Decimal(i+1), str(i)) for i in range(length)], [], None, 4)
                    actual = [p.value for p in splits.align(runner, course)]
                    expected = [None]*4
                    if assignments:
                        for i in range(length):
                            positions = {p[i] for p in assignments}
                            if len(positions) == 1:
                                expected[positions.pop()] = Decimal(i+1)
                    self.assertEqual(actual, expected, (course, observed))

    def test_ambiguous_gap_retains_only_finish_leg(self):
        def drop(result):
            records = result.findall("SplitTime", NS)
            for i in (0,1): result.remove(records[i])
        out = report(mutate_runner(2, drop))
        self.assertEqual(by_runner(out, "C1/P3/R1", "seconds"), [None,None,None,None,"35"])
        self.assertIn("ambiguous repeated visit", out["runners"][2]["endpoints"][1]["issue"])

    def test_invalid_time_does_not_bridge(self):
        for raw in ["", "NaN", "Infinity", "-3", "fail"]:
            def change(r): r.findall("SplitTime/Time", NS)[1].text=raw
            out = report(mutate_runner(0, change))
            self.assertEqual(by_runner(out,"C1/P1/R1","seconds"),["50",None,None,"90","40"])

    def test_inversion_quarantines_both_conflicting_times(self):
        def change(r): r.findall("SplitTime/Time", NS)[1].text = "190"
        out = report(mutate_runner(0, change))
        self.assertEqual(by_runner(out, "C1/P1/R1", "seconds"), ["50",None,None,None,"40"])

    def test_fractional_and_equal_seconds(self):
        def change(r):
            for t,v in zip(r.findall("SplitTime/Time", NS),("50.1","125.3","125.3","260.5")): t.text=v
        out = report(mutate_runner(0, change))
        self.assertEqual(by_runner(out,"C1/P1/R1","seconds"),["50.1","75.2",None,"135.2","39.5"])

    def test_dns_with_data_never_changes_benchmark(self):
        def change(r): r.find("Status", NS).text="DidNotStart"
        out = report(mutate_runner(2, change))
        self.assertEqual(by_runner(out, "C1/P3/R1","rank"), [None]*5)
        self.assertEqual(out["legs"][2]["best_seconds"], "45")

    def test_sequence_mismatch_requires_decision(self):
        def change(r): r.findall("SplitTime/ControlCode", NS)[1].text="99"
        data=mutate_runner(0, change)
        with self.assertRaisesRegex(ValueError, "shared OK"):
            report(data)
        out=report(data, ["31","45","31","80"])
        self.assertEqual(by_runner(out,"C1/P1/R1","rank"), [None]*5)
        self.assertEqual(out["reference"], "operator")

    def test_declared_length_and_namespace(self):
        with self.assertRaisesRegex(ValueError,"control count"):
            report(DATA, ["31","45"])
        with self.assertRaisesRegex(ValueError,"namespace"):
            splits.load(b'<ResultList iofVersion="3.0"/>')

    def test_race_and_individual_course_grouping(self):
        root = E.fromstring(DATA)
        cls = root.find("ClassResult", NS)
        person = cls.find("PersonResult", NS)
        result = copy.deepcopy(person.find("Result", NS)); result.set("raceNumber", "2")
        course = E.SubElement(result, TAG+"Course"); E.SubElement(course,TAG+"Id").text="Z"
        person.append(result)
        groups = splits.load(E.tostring(root))[1]
        self.assertEqual([(key[2],key[3],len(rs)) for key,rs in groups],
                         [("1","G",4),("2","Z",1)])


if __name__ == "__main__":
    unittest.main()
