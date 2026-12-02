import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from causal_post import main
from engine import Broadcast
from oracle import audit
from scenario import Invalid, digest, load_scenario, read_json, report, restore, snapshot

HERE = Path(__file__).resolve().parent
FIXTURE = read_json(HERE / "examples/reunion.json")


class BroadcastTests(unittest.TestCase):
    def test_reunion_and_concurrency(self):
        lab, frames = load_scenario(FIXTURE)
        self.assertEqual(frames[2]["status"], "link-down")
        self.assertEqual(frames[7]["held"][0]["missing"], {"A": [1, 1], "B": [1, 1]})
        self.assertEqual(frames[9]["status"], "duplicate-buffered")
        self.assertEqual(frames[11]["delivered"], ["A:1", "B:1", "B:2"])
        self.assertEqual(frames[12]["status"], "duplicate-delivered")
        self.assertEqual(frames[14]["delivered"], ["C:1"])
        self.assertEqual(frames[14]["held"][0]["id"], "B:2")
        state = lab.state()
        self.assertEqual(len({tuple(n["log"]) for n in state["nodes"].values()}), 3)
        self.assertTrue(all(n["clock"] == [1, 2, 1] for n in state["nodes"].values()))
        self.assertEqual(report(lab, frames)["oracle"]["deliveries"], 12)

    def test_received_but_held_messages_do_not_influence_new_post(self):
        lab, _ = load_scenario(FIXTURE, 10)
        frame = lab.apply({"op": "post", "at": "C", "text": "Independent follow-up"})
        self.assertEqual(frame["stamp"], [0, 0, 2])
        self.assertTrue(audit(lab.net)["ok"])

    def test_self_retries_equal_bodies_and_sequence_range(self):
        sim = Broadcast(["A", "B"])
        messages = [sim.post("A", "identical body") for _ in range(4)]
        for m in reversed(messages):
            self.assertEqual(sim.receive("A", m), ("duplicate-delivered", []))
        sim.receive("B", messages[-1])
        self.assertEqual(sim.missing(sim.nodes["B"], messages[-1]), {"A": [1, 3]})
        for m in messages[:-1]:
            sim.receive("B", m)
        self.assertEqual(sim.nodes["B"].log, [m.id for m in messages])
        self.assertTrue(audit(sim)["ok"])

    def test_oracle_rejects_causal_reversal_and_duplicate(self):
        lab, _ = load_scenario(FIXTURE)
        log = lab.net.nodes["C"].log
        log[1], log[2] = log[2], log[1]
        log.append("B:2")
        violations = audit(lab.net)["violations"]
        self.assertIn("C: B:1 preceded dependencies ['A:1']", violations)
        self.assertIn("C: duplicate delivery B:2", violations)

    def test_long_reverse_release_and_no_historical_frames(self):
        from unittest.mock import patch
        from scenario import Lab
        lab = Lab(["A", "B"])
        for i in range(200):
            lab.apply({"op": "post", "at": "A", "text": str(i)}, capture=False)
        for i in range(200, 1, -1):
            lab.apply({"op": "arrive", "at": "B", "id": f"A:{i}"}, capture=False)
        saved = snapshot(lab)
        with patch.object(Lab, "held", autospec=True, side_effect=Lab.held) as held:
            resumed = restore(saved)
            self.assertEqual(held.call_count, 2)  # Each node once in final state.
        frame = resumed.apply({"op": "arrive", "at": "B", "id": "A:1"})
        self.assertEqual(frame["delivered"], [f"A:{i}" for i in range(1, 201)])
        self.assertEqual(resumed.net.nodes["B"].wakeups, 199)
        self.assertFalse(resumed.net.nodes["B"].waiting)

    def test_every_restart_boundary(self):
        whole, full_trace = load_scenario(FIXTURE)
        for i in range(len(FIXTURE["steps"]) + 1):
            with self.subTest(i=i):
                prefix, first = load_scenario(FIXTURE, i)
                restarted = restore(json.loads(json.dumps(snapshot(prefix))))
                rest = [restarted.apply(s) for s in FIXTURE["steps"][i:]]
                self.assertEqual(first + rest, full_trace)
                self.assertEqual(snapshot(restarted), snapshot(whole))

    def test_snapshot_rejects_inconsistent_states_and_histories(self):
        lab, _ = load_scenario(FIXTURE, 10)
        original = snapshot(lab)
        for field, mutate, expected in [
            ("format", lambda _: "new-format", "unsupported"),
            ("sha256", lambda _: "xyz", "digest"),
            ("state", lambda _: {"nodes": {}}, "differs from replay"),
            ("scenario", lambda _: {"nodes": ["A"], "steps": [{"op": "other"}]}, "unknown operation"),
        ]:
            with self.subTest(field=field):
                bad = copy.deepcopy(original)
                bad[field] = mutate(bad[field])
                if field in ("state", "scenario"):
                    bad["sha256"] = digest({k: v for k, v in bad.items() if k != "sha256"})
                with self.assertRaisesRegex(Invalid, expected):
                    restore(bad)

    def test_bad_inputs(self):
        bad_steps = [
            None, [], {}, {"op": []}, {"op": "unknown"},
            {"op": "post", "at": "A", "text": 3},
            {"op": "post", "at": "A", "text": "\udc00"},
            {"op": "post", "at": "unknown", "text": ""},
            {"op": "arrive", "at": "A", "id": "B:1"},
            {"op": "arrive", "at": [], "id": "B:1"},
            {"op": "cut", "a": "A", "b": "A"},
            {"op": "heal", "a": "A", "b": "B", "c": "B"},
        ]
        for step in bad_steps:
            with self.subTest(step=repr(step)):
                with self.assertRaisesRegex(Invalid, "step 1"):
                    load_scenario({"nodes": ["A", "B"], "steps": [step]})
        for nodes in ([], ["A", "A"], ["a:2"], [True], "A"):
            with self.assertRaises(Invalid):
                load_scenario({"nodes": nodes, "steps": []})
        for until in (-1, 18):
            with self.assertRaises(Invalid):
                load_scenario(FIXTURE, until)

    def test_cli_checkpoint_failed_suffix_preserves_file(self):
        with tempfile.TemporaryDirectory(dir=HERE) as folder:
            target = Path(folder) / "saved.json"
            suffix = Path(folder) / "suffix.json"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                code = main(["run", str(HERE / "examples/reunion.json"), "--until", "10",
                             "--snapshot", str(target)])
                self.assertEqual(code, 0)
                old = target.read_bytes()
                suffix.write_text('{"steps":[{"op":"heal","a":"A","b":"C"},{"op":"bad"}]}')
                self.assertEqual(main(["resume", str(target), str(suffix),
                                       "--snapshot", str(target)]), 2)
                self.assertEqual(target.read_bytes(), old)
                suffix.write_text('{"steps":[],"steps":[]}')
                self.assertEqual(main(["resume", str(target), str(suffix)]), 2)
                suffix.write_text('{"steps": NaN}')
                self.assertEqual(main(["resume", str(target), str(suffix)]), 2)
                self.assertEqual(main(["resume", str(target),
                                       str(HERE / "examples/after-step10.json"),
                                       "--snapshot", str(target)]), 0)
            self.assertEqual(len(restore(read_json(target)).history), 17)


if __name__ == "__main__":
    unittest.main()
