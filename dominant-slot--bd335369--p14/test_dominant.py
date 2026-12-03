import itertools
import json
from pathlib import Path
import unittest

from dominant_slot import Frame, arbitrate, parse_scenario, simulate
from probe import prefix


HERE = Path(__file__).parent


def example(name):
    return simulate(*parse_scenario(json.loads((HERE / "examples" / name).read_text())))


def frame(name, identifier, kind="data", arrival=0, station=None):
    return Frame(name, station or name, arrival, identifier, kind)


class Arbitration(unittest.TestCase):
    def test_every_distinct_ordered_six_bit_pair(self):
        # Spread the six variable bits across both ends of the 11-bit ID.
        def expand(v):
            return ((v >> 3) << 8) | (v & 7)
        for x, y in itertools.permutations(range(64), 2):
            a, b = expand(x), expand(y)
            ticks, winners = arbitrate([frame("a", a), frame("b", b)], 0)
            self.assertEqual(winners, ["a" if a < b else "b"])
            conflicts = [tick for tick in ticks if tick["lost"]]
            self.assertEqual(len(conflicts), 1)
            self.assertEqual(conflicts[0]["field"], f"ID{(a ^ b).bit_length() - 1}")

    def test_every_id_and_rtr_against_independently_stuffed_streams(self):
        for identifier in range(2048):
            for kind in ("data", "remote"):
                ticks, _ = arbitrate([frame("a", identifier, kind)], 0)
                oracle = prefix(identifier, kind == "remote")
                self.assertEqual([(t["logical"], str(t["bus"])) for t in ticks], oracle)
                self.assertEqual(ticks[-1]["field"], "RTR")

    def test_all_ids_data_beats_remote_precisely_at_rtr(self):
        for identifier in range(2048):
            ticks, winners = arbitrate([frame("r", identifier, "remote"), frame("d", identifier)], 27)
            losses = [t for t in ticks if t["lost"]]
            self.assertEqual(winners, ["d"])
            self.assertEqual(len(losses), 1)
            self.assertEqual((losses[0]["field"], losses[0]["logical"], losses[0]["lost"]),
                             ("RTR", 12, ["r"]))
            self.assertEqual(losses[0]["tick"], 26 + len(ticks))

    def test_classroom(self):
        r = example("classroom.json")
        first = r["rounds"][0]
        self.assertEqual([t["tick"] for t in first["ticks"] if t["logical"] is None], [5, 11])
        self.assertEqual([(e["frame"], e["logical"], e["tick"]) for e in first["losses"]],
                         [("delta", 11, 13), ("poll", 12, 14)])
        self.assertEqual([x["start"] for x in r["rounds"]], [0, 24, 48, 72])
        self.assertEqual(r["arbitration_wins"], ["sample", "poll", "delta", "late"])
        self.assertEqual(r["attempts"], {"sample": 1, "poll": 2, "delta": 3, "late": 3})
        self.assertEqual(r["pending"], [])

    def test_tie_has_no_synthetic_completion(self):
        r = example("tie.json")
        self.assertEqual(r["status"], "tie")
        self.assertEqual(r["rounds"][0]["survivors"], ["A", "B"])
        self.assertIsNone(r["rounds"][0]["next_open"])
        self.assertEqual(r["rounds"][0]["retry"], ["C"])
        self.assertEqual(r["arbitration_wins"], [])
        self.assertEqual(r["attempts"]["D"], 0)
        self.assertCountEqual(r["pending"], ["A", "B", "C", "D"])

    def test_same_station_fifo_and_boundary_arrivals(self):
        frames = [frame("first", 500, station="s"), frame("queued", 1, station="s")]
        reopen = simulate(6, frames[:1])["rounds"][0]["next_open"]
        frames += [frame("at_open", 2, arrival=reopen), frame("after", 0, arrival=reopen + 1)]
        rounds = simulate(6, frames)["rounds"]
        self.assertEqual([r["survivors"][0] for r in rounds], ["first", "queued", "after", "at_open"])
        self.assertCountEqual(rounds[1]["candidates"], ["queued", "at_open"])

    def test_empty_and_idle(self):
        self.assertEqual(simulate(0, [])["rounds"], [])
        rounds = simulate(0, [frame("later", 12, arrival=100), frame("now", 20)])["rounds"]
        self.assertEqual([r["start"] for r in rounds], [0, 100])

    def test_input_validation(self):
        row = {"name":"a", "station":"s", "arrival":0, "id":"0x7ff", "kind":"data"}
        self.assertEqual(parse_scenario({"tail_ticks": 0, "frames": [row]})[1][0].identifier, 2047)
        for key, wrong in (("id", 2048), ("id", -1), ("id", True), ("kind","error"), ("arrival",False),
                           ("name","no spaces"), ("arrival",-1), ("id","0xXYZ"), ("station", "")):
            with self.subTest(key=key, wrong=wrong), self.assertRaises(ValueError):
                parse_scenario({"tail_ticks": 0, "frames": [dict(row, **{key: wrong})]})
        for data in ({"tail_ticks": 0, "frames":[row,row]}, {"frames":[]},
                     {"tail_ticks": True, "frames":[]}, {"tail_ticks":0, "frames":{}}):
            with self.assertRaises(ValueError):
                parse_scenario(data)


if __name__ == "__main__":
    unittest.main()
