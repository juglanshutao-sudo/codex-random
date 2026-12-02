import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path

from cuefade import compile_score, replay, unique_keys


ROOT = Path(__file__).resolve().parents[1]
SCORE = json.loads((ROOT / "examples/last-ferry.json").read_text())


class Rehearsal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "rehearsal"
        self.show = copy.deepcopy(SCORE)

    def compile(self):
        return compile_score(self.show, self.out)

    def frame(self, t):
        return list(replay(self.out / "frames.csv", t).values())

    def test_crossfade_handoff_and_held_output(self):
        self.compile()
        self.assertEqual(self.frame(627), [500, 72, 96, 32])
        self.assertEqual(self.frame(750), [750, 24, 144, 240])
        self.assertEqual(self.frame(2125), [2125, 0, 0, 0])
        with (self.out / "trace.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows[3]["before_exact"], "765/8")
        self.assertEqual(rows[4]["source"], "LX1")
        self.assertEqual(rows[4]["action"], "track")

    def test_aligned_endpoint_once(self):
        self.show["step_ms"] = 125
        self.compile()
        with (self.out / "frames.csv").open() as f:
            times = [int(r["time_ms"]) for r in csv.DictReader(f)]
        self.assertEqual(times, list(range(0, 2126, 125)))
        self.assertEqual(self.frame(625), [625, 48, 120, 240])

    def test_preset_only(self):
        self.show.update(duration_ms=0, cues=[])
        self.compile()
        self.assertEqual(self.frame(0), [0, 0, 0, 32])
        with self.assertRaises(ValueError):
            self.frame(1)

    def test_invalid_settings_do_not_publish(self):
        for mutate in [
                lambda s: s["patch"]["pier.wash"].update(address=48),
                lambda s: s["scenes"]["door"].update(no_such_light=12),
                lambda s: s["cues"][1].update(at_ms=0),
                lambda s: s["cues"][1].update(id="LX1"),
                lambda s: s["cues"][-1].update(fade_ms=751),
                lambda s: s.update(step_ms=True)]:
            with self.subTest(mutate=mutate):
                self.show = copy.deepcopy(SCORE)
                mutate(self.show)
                with self.assertRaises(ValueError):
                    self.compile()
                self.assertFalse(self.out.exists())

    def test_refuse_existing_directory(self):
        self.compile()
        original = (self.out / "calls.txt").read_bytes()
        with self.assertRaises(ValueError):
            self.compile()
        self.assertEqual(original, (self.out / "calls.txt").read_bytes())

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            json.loads('{"lamp": 0, "lamp": 100}', object_pairs_hook=unique_keys)

    def test_invalid_replay_headers(self):
        bad = ("U1.001 A,U1.001 A", "time_ms", "", "U1.001 A,U1.001 B",
               "U1.001 A,U1.002 A", "U1.000 A", "U1.513 A", "U1.002 B,U1.001 A")
        for columns in bad:
            with self.subTest(columns=columns):
                path = self.out.parent / "bad.csv"
                values = ",".join("240" for _ in columns.split(","))
                path.write_text(f"time_ms,{columns}\n0,{values}\n")
                with self.assertRaises(ValueError):
                    replay(path, 0)

    def test_discrete_timing_from_go(self):
        self.show = json.loads((ROOT / "examples/departure.json").read_text())
        self.compile()
        self.assertEqual(self.frame(500), [500, 135, 0, 0])
        self.assertEqual(self.frame(1000), [1000, 90, 0, 200])
        self.assertEqual(self.frame(3000), [3000, 0, 0, 200])
        self.assertEqual(self.frame(5000), [5000, 0, 120, 200])
        self.assertEqual(self.frame(7000), [7000, 0, 240, 200])

    def test_delayed_move_supersedes_running_fade(self):
        self.show["cues"][1]["timing"] = {"pier.wash": {"delay_ms": 250, "fade_ms": 500}}
        self.compile()
        self.assertEqual(self.frame(500), [500, 96, 96, 32])
        self.assertEqual(self.frame(750), [750, 72, 144, 240])

    def test_takeover_cancels_delayed_move(self):
        self.show["cues"][0]["timing"] = {"pier.wash": {"delay_ms": 750, "fade_ms": 250}}
        self.compile()
        self.assertEqual(self.frame(750), [750, 0, 144, 240])

    def test_discrete_timing_validation(self):
        for timing in ({"boat.rim": {"delay_ms": 1, "fade_ms": 1}},
                       {"pier.wash": {"delay_ms": 1500, "fade_ms": 500}},
                       {"pier.wash": {"delay_ms": -1, "fade_ms": 0}},
                       {"pier.wash": {"fade_ms": 100}}):
            with self.subTest(timing=timing):
                self.show["cues"][1]["timing"] = timing
                with self.assertRaises(ValueError):
                    self.compile()
                self.assertFalse(self.out.exists())
