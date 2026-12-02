import copy
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET

from history_witness.history import parse_records, read_history, HistoryError, loads
from history_witness.search import check, Limits
from history_witness.replay import replay, WitnessError
from history_witness.reduce import minimize
from history_witness.render import render_svg
from history_witness.record import record_demo
from oracle import oracle, sequential
from test_v0 import history

ROOT = Path(__file__).resolve().parents[1]


def generated(seed, model, n):
    rng = random.Random(seed)
    initial = {"cas-register": 0, "keyed-register": {"a": 0, "b": 0}, "queue": [], "set": []}[model]
    calls, ends, points = [], [], []
    for i in range(n):
        start = rng.randrange(0, 8)
        end = start + rng.randrange(1, 8)
        point = rng.uniform(start + .1, end - .1)
        if model in ("cas-register", "keyed-register"):
            fun = rng.choice(["read", "write", "cas"])
            args = {} if fun == "read" else {"value": rng.randrange(2)}
            if fun == "cas":
                args["expected"] = rng.randrange(2)
            if model == "keyed-register":
                args["key"] = rng.choice(["a", "b"])
                if i == n - 1 and seed % 3 == 0:
                    fun, args = "read_many", {"keys": ["a", "b"]}
        elif model == "queue":
            fun = rng.choice(["enqueue", "dequeue", "peek"])
            args = {"value": rng.choice([None, 0, 1])} if fun == "enqueue" else {}
        else:
            fun = rng.choice(["add", "remove", "contains", "snapshot"])
            args = {} if fun == "snapshot" else {"value": rng.randrange(2)}
        calls.append({"type": "invoke", "id": str(i), "client": str(i), "time": start, "op": fun, "args": args})
        ends.append(end)
        points.append(point)
    state, results = copy.deepcopy(initial), {}
    for i in sorted(range(n), key=lambda i: points[i]):
        state, value = sequential(model, state, calls[i])
        results[i] = copy.deepcopy(value)
    events = []
    for i, call in enumerate(calls):
        events.append(call)
        status = rng.choice(["ok"] * 7 + ["pending", "info"])
        if status == "pending":
            continue
        end = {"type": status, "id": str(i), "client": str(i), "time": ends[i]}
        if status == "ok":
            end["result"] = results[i]
            if seed % 2 and i == n - 1:
                end["result"] = "deliberate-mutation"
        events.append(end)
    events.sort(key=lambda e: e["time"])
    return parse_records([{"type": "meta", "format": "history-witness/v1", "model": model,
                           "initial": initial, "clock": "logical"}] + events)


class OracleAgreement(unittest.TestCase):
    def compare(self, h):
        expected = "linearizable" if oracle(h.records) else "nonlinearizable"
        for memo, partition in [(False, "off"), (True, "off"), (True, "auto")]:
            result = check(h, Limits(seconds=10), memo=memo, partition=partition)
            self.assertEqual(expected, result["status"], (h.records, memo, partition))
            if expected == "linearizable":
                self.assertTrue(replay(result["witness"])["valid"])

    def test_seeded_all_models_up_to_eight(self):
        for model in ("cas-register", "keyed-register", "queue", "set"):
            for seed in range(32):
                with self.subTest(model=model, seed=seed):
                    self.compare(generated(seed, model, 8 if seed >= 28 else 1 + seed % 7))

    def test_exhaustive_read_results_under_three_interval_patterns(self):
        patterns = [(0, 8, 1, 9, 2, 5, 3, 7), (0, 1, 2, 3, 4, 5, 6, 7),
                    (0, 6, 1, 2, 3, 4, 5, 7)]
        for pattern in patterns:
            for a, b in itertools.product((0, 1, 2, 3), repeat=2):
                h = history("cas-register", 0, [("wa", pattern[0], pattern[1], "write", {"value": 1}, None),
                    ("wb", pattern[2], pattern[3], "write", {"value": 2}, None),
                    ("ra", pattern[4], pattern[5], "read", {}, a), ("rb", pattern[6], pattern[7], "read", {}, b)])
                self.compare(h)

    def test_all_original_examples(self):
        for path in sorted((ROOT / "examples").glob("*.jsonl")):
            h = read_history(path)
            if not h.meta["model"].startswith("python:"):
                self.compare(h)


class Semantics(unittest.TestCase):
    def test_fail_vs_uncertain(self):
        records = list(read_history(ROOT / "examples/pending-observed.jsonl").records)
        records[2] = {**records[2], "type": "fail"}
        self.assertEqual("nonlinearizable", check(parse_records(records))["status"])

    def test_pending_queue_dequeue_can_enable_read(self):
        h = history("queue", [1, 2], [("pending-pop", 0, None, "dequeue", {}, None),
            ("pop", 1, 2, "dequeue", {}, {"empty": False, "value": 2})])
        self.assertEqual("linearizable", check(h)["status"])

    def test_boolean_not_integer(self):
        h = history("cas-register", True, [("r", 0, 1, "read", {}, 1)])
        self.assertEqual("nonlinearizable", check(h)["status"])

    def test_queue_null_distinct_from_empty(self):
        h = history("queue", [None], [("r", 0, 1, "dequeue", {}, {"empty": False, "value": None})])
        self.assertEqual("linearizable", check(h)["status"])

    def test_state_in_memo_key(self):
        # Both write orders select the same operation set but leave different states.
        h = history("cas-register", 0, [("a", 0, 4, "write", {"value": 1}, None),
            ("b", 1, 5, "write", {"value": 2}, None), ("r", 6, 7, "read", {}, 1)])
        self.assertEqual("linearizable", check(h)["status"])

    def test_nondeterministic_plugin_retains_exact_branch(self):
        h = history("python:tests.choice_plugin:make_model", 0, [
            ("choose", 0, 1, "choose", {}, "chosen"), ("read", 2, 3, "read", {}, 2)])
        result = check(h)
        self.assertEqual("linearizable", result["status"])
        self.assertEqual(2, result["witness"]["order"][0]["state"])
        self.assertFalse(replay(result["witness"])["independent_builtin_evaluator"])
        bad = copy.deepcopy(result["witness"])
        bad["order"][0]["state"] = 1
        with self.assertRaises(WitnessError):
            replay(bad)

    def test_cross_key_projection_would_hide_failure(self):
        h = read_history(ROOT / "examples/atomic-torn-read.jsonl")
        result = check(h)
        self.assertEqual("nonlinearizable", result["status"])
        self.assertEqual(1, len(result["partition"]["groups"]))
        # Illegally split the atomic operations; both one-key projections pass.
        for key in ("a", "b"):
            projected = history("cas-register", 0, [("write", 0, 5, "write", {"value": 1}, None),
                ("read", 1, 4, "read", {}, 1 if key == "a" else 0)])
            self.assertEqual("linearizable", check(projected)["status"])

    def test_component_transitive_union_and_global_witness(self):
        h = history("keyed-register", {"a": 0, "b": 0, "c": 0, "d": 0}, [
            ("ab", 0, 3, "write_many", {"values": {"a": 1, "b": 1}}, None),
            ("bc", 1, 4, "write_many", {"values": {"b": 1, "c": 1}}, None),
            ("d", 2, 5, "write", {"key": "d", "value": 1}, None),
            ("r", 6, 7, "read_many", {"keys": ["a", "c"]}, {"a": 1, "c": 1})])
        r = check(h)
        self.assertEqual(2, len(r["partition"]["groups"]))
        self.assertTrue(replay(r["witness"])["valid"])

    def test_actual_recorded_races(self):
        for kind in ("cas", "queue", "set"):
            for implementation, expected in (("locked", "linearizable"), ("racy", "nonlinearizable")):
                for _ in range(3):
                    h = record_demo(kind, implementation)
                    self.assertEqual(expected, check(h)["status"], (kind, implementation))


class InputAndBudgets(unittest.TestCase):
    def test_parse_rejections(self):
        original = list(read_history(ROOT / "examples/stale-read.jsonl").records)
        mutations = []
        r = copy.deepcopy(original); r[2]["id"] = "absent"; mutations.append(r)
        r = copy.deepcopy(original); del r[2]["result"]; mutations.append(r)
        r = copy.deepcopy(original); r[2]["time"] = -1; mutations.append(r)
        r = copy.deepcopy(original); r[2]["time"] = 1.5; mutations.append(r)
        r = copy.deepcopy(original); r[2]["client"] = "wrong"; mutations.append(r)
        r = copy.deepcopy(original); r[3]["id"] = "w"; mutations.append(r)
        r = copy.deepcopy(original); r[2]["type"] = "info"; del r[2]["result"]; r[3]["client"] = "w"; mutations.append(r)
        r = copy.deepcopy(original); r[0]["clock"] = "wall-clocks-on-different-hosts"; mutations.append(r)
        for records in mutations:
            with self.assertRaises(HistoryError):
                parse_records(records)
        with self.assertRaises(HistoryError):
            loads('{"a":1,"a":2}')
        with self.assertRaises(HistoryError):
            loads('{"a":NaN}')

    def test_three_distinct_budgets(self):
        h = read_history(ROOT / "examples/double-cas.jsonl")
        for limits, reason in [(Limits(states=0), "state_budget"),
                               (Limits(steps=0), "transition_budget"),
                               (Limits(seconds=0), "time_budget")]:
            r = check(h, limits)
            self.assertEqual(("unknown", reason), (r["status"], r["reason"]))
            self.assertNotIn("witness", r)

    def test_long_sequential_no_recursion_error(self):
        h = history("cas-register", 0, [(str(i), 2*i, 2*i+1, "read", {}, 0) for i in range(1100)])
        self.assertEqual("linearizable", check(h, Limits(seconds=15))["status"])

    def test_empty_history(self):
        self.assertEqual("linearizable", check(history("queue", [], []))["status"])

    def test_replay_tampering(self):
        w = check(read_history(ROOT / "examples/independent-keys.jsonl"))["witness"]
        mutations = []
        x = copy.deepcopy(w); x["order"].reverse(); mutations.append(x)
        x = copy.deepcopy(w); x["dropped"] = [x["order"].pop()["id"]]; mutations.append(x)
        x = copy.deepcopy(w); x["final_state"] = {}; mutations.append(x)
        x = copy.deepcopy(w); x["history"][0]["initial"] = {}; mutations.append(x)
        x = copy.deepcopy(w); x["order"][0]["result"] = 1; mutations.append(x)
        for x in mutations:
            with self.assertRaises(WitnessError):
                replay(x)

    def test_minimize_preserves_events_and_is_one_minimal(self):
        h = read_history(ROOT / "examples/set-lost-update.jsonl")
        report, reduced = minimize(h)
        self.assertEqual("one_minimal", report["minimality"])
        self.assertEqual("nonlinearizable", check(reduced)["status"])
        self.assertEqual([r for r in h.records if r["type"] == "meta" or r["id"] in report["retained_ids"]], list(reduced.records))
        old = {op.id: op for op in h.operations}
        for a in reduced.operations:
            for b in reduced.operations:
                if old[a.id].end is not None and old[a.id].end < old[b.id].call:
                    self.assertLess(a.end, b.call)
        for op in reduced.operations:
            self.assertEqual("linearizable", check(reduced.subset(o.id for o in reduced.operations if o.id != op.id))["status"])

    def test_reducer_never_treats_unknown_as_failure(self):
        h = read_history(ROOT / "examples/double-cas.jsonl")
        report, reduced = minimize(h, max_checks=1)
        self.assertEqual("incomplete", report["minimality"])
        self.assertEqual(h.digest, reduced.digest)

    def test_svg_escapes_untrusted_labels(self):
        h = history("cas-register", 0, [("<script>&", 0, 1, "read", {}, 0)])
        svg = render_svg(h, check(h))
        ET.fromstring(svg)
        self.assertNotIn("<script>", svg)
        self.assertIn("&lt;script&gt;&amp;", svg)
        control = history("cas-register", 0, [("nul\0label", 0, 1, "read", {}, 0)])
        ET.fromstring(render_svg(control, check(control)))


class CLITest(unittest.TestCase):
    def command(self, *args, expected=0):
        r = subprocess.run([sys.executable, "-m", "history_witness", *map(str, args)],
                           cwd=ROOT, capture_output=True, text=True, timeout=20)
        self.assertEqual(expected, r.returncode, (r.stdout, r.stderr))
        return json.loads(r.stdout or r.stderr)

    def test_check_reopen_replay_render_minimize(self):
        with tempfile.TemporaryDirectory() as d:
            witness, report, svg = [Path(d)/n for n in ("w.json", "r.json", "r.svg")]
            self.command("check", "examples/pending-observed.jsonl", "--witness", witness, "--output", report)
            self.assertTrue(self.command("replay", witness)["valid"])
            self.command("render", "examples/pending-observed.jsonl", "--analysis", report, "--output", svg)
            ET.parse(svg)
            reduced, minim = Path(d)/"min.jsonl", Path(d)/"min.json"
            self.command("minimize", "examples/double-cas.jsonl", "--output", reduced, "--report", minim)
            self.command("check", reduced, expected=1)

    def test_unknown_and_error_exit_codes(self):
        self.command("check", "examples/double-cas.jsonl", "--max-states", "0", expected=2)
        self.command("check", "examples/double-cas.jsonl", "--max-seconds", "0", expected=2)
        self.command("check", "examples/double-cas.jsonl", "--model", "queue", expected=3)
        self.command("check", "not-a-file.jsonl", expected=3)
        self.command("check", "examples/double-cas.jsonl", "--max-seconds", "nan", expected=3)

    def test_output_collision_and_stale_witness(self):
        self.command("check", "examples/double-cas.jsonl", "--output", "examples/double-cas.jsonl", expected=3)
        self.command("check", "examples/custom-counter.jsonl", expected=3)
        with tempfile.TemporaryDirectory() as d:
            witness = Path(d)/"w.json"
            self.command("check", "examples/overlap-register.jsonl", "--witness", witness)
            self.command("check", "examples/double-cas.jsonl", "--witness", witness, expected=1)
            self.command("replay", witness, expected=3)
            self.assertEqual("history-witness-no-certificate/v1", json.loads(witness.read_text())["format"])

    def test_plugin_example(self):
        self.assertEqual("linearizable", self.command("check", "examples/custom-counter.jsonl", "--allow-plugin")["status"])

    def test_blocked_plugin_wall_budget(self):
        # Custom code loops forever in transitions; CLI worker must be terminated.
        with tempfile.TemporaryDirectory() as d:
            h = history("python:tests.blocked_plugin:make_model", 0,
                        [("a", 0, 1, "read", {}, 0)])
            path = Path(d)/"blocked.jsonl"
            h.write(path)
            begin = time.monotonic()
            r = self.command("check", path, "--max-seconds", ".2", "--allow-plugin", expected=2)
            self.assertEqual("wall_time_budget", r["reason"])
            self.assertLess(time.monotonic() - begin, 2.0)


if __name__ == "__main__":
    unittest.main()
