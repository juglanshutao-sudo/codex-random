import copy
import itertools
import unittest

import sidebreak as sb


def album(times, gaps, groups=None, cap=("0:10", "0:10")):
    def track(i):
        item = {"title": f"曲{i+1}", "duration": times[i]}
        if i < len(gaps):
            item["gap_after"] = gaps[i]
        if groups and groups[i]:
            item["group"] = groups[i]
        return item
    return {"title": "现场", "sides": {s: {"capacity": c} for s, c in zip("AB", cap)},
            "tracks": [track(i) for i in range(len(times))]}


def run(raw, stock=None):
    return sb.plan(sb.read_album(raw), stock)


class SideBreakTests(unittest.TestCase):
    def test_exact_and_omitted_gap(self):
        a = album(["0:05.001", "0:04.998", "0:10"], ["0:00.001", "0:07"], ["I", "I", None])
        result = run(a)
        self.assertEqual(result["status"], "fits")
        self.assertEqual(result["split_after"], 2)
        self.assertEqual(result["sides"]["A"]["remaining_ms"], 0)
        self.assertEqual(result["sides"]["A"]["cues"][1]["start_ms"], 5002)
        self.assertEqual(result["skipped_gap_ms"], 7000)
        a["sides"]["B"]["tail"] = "0:00.001"
        fail = run(a)
        self.assertEqual(fail["status"], "over_capacity")
        self.assertEqual(fail["minimum_extension_ms"], 1)
        self.assertEqual(fail["candidates"][1]["b_remaining_ms"], -1)

    def test_no_legal_cut_keeps_group(self):
        a = album(["0:02", "0:03"], ["0:00"], ["雨", "雨"])
        r = run(a)
        self.assertEqual(r["status"], "no_boundary")
        self.assertIsNone(r["split_after"])
        self.assertEqual(r["candidates"][0]["locked_group"], "雨")

    def test_external_stock_example(self):
        r = run(album(["7:00", "3:00"], ["0:02"]), "C14")
        self.assertEqual([r["sides"][s]["remaining_ms"] for s in "AB"], [0, 240000])

    def test_stock_override_preserves_reserved_time(self):
        a = album(["7:00", "3:00"], ["0:02"])
        a["sides"]["A"].update(head="0:01.002", tail="0:00.001")
        self.assertEqual(run(a, "C14")["minimum_extension_ms"], 1003)

    def test_group_validation(self):
        a = album(["0:04"] * 3, ["0:00"] * 2, ["suite", None, "suite"])
        with self.assertRaisesRegex(ValueError, "连续"):
            run(a)

    def test_bad_input(self):
        a = album(["0:01", "0:01"], ["0:00"])
        for value in [False, 2, None, "+1:00", "1:60", "1:00.1234", " 1:30", "0:00", "1:2"]:
            candidate = copy.deepcopy(a)
            candidate["tracks"][0]["duration"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                run(candidate)
        a["tracks"][-1]["gap_after"] = "0:01"
        with self.assertRaisesRegex(ValueError, "末曲"):
            run(a)

    def test_all_small_candidates_against_recording_clock(self):
        # Oracle simulates playback, independently of production prefix arithmetic.
        count = 0
        for n in range(2, 5):
            for d in itertools.product([1, 3], repeat=n):
                for g in itertools.product([0, 2], repeat=n-1):
                    for locks in itertools.product([False, True], repeat=n-1):
                        groups = [1]
                        for locked in locks:
                            groups.append(groups[-1] if locked else groups[-1]+1)
                        a = album([f"0:0{x}" for x in d], [f"0:0{x}" for x in g],
                                  [str(x) for x in groups], cap=("0:06", "0:09"))
                        a["sides"]["A"]["head"] = "0:01"
                        a["sides"]["B"]["tail"] = "0:02"
                        observed = run(a)
                        expected = []
                        for i, locked in enumerate(locks, start=1):
                            got = observed["candidates"][i-1]
                            if locked:
                                self.assertIn("locked_group", got)
                                continue
                            clocks = [1, 2]
                            for j, seconds in enumerate(d):
                                s = int(j >= i)
                                if j not in (0, i):
                                    clocks[s] += g[j-1]
                                clocks[s] += seconds
                            spare = [6-clocks[0], 9-clocks[1]]
                            self.assertEqual([got["a_remaining_ms"], got["b_remaining_ms"]],
                                             [v*1000 for v in spare])
                            cost = [max(0, -v) for v in spare]
                            expected.append((max(cost), sum(cost), abs(spare[0]-spare[1]),
                                             -min(spare), i))
                        if expected:
                            winner = min(expected)
                            self.assertEqual(observed["split_after"], winner[-1])
                            self.assertEqual(observed["minimum_extension_ms"], winner[0]*1000)
                        else:
                            self.assertEqual(observed["status"], "no_boundary")
                        count += 1
        self.assertEqual(count, 1168)
