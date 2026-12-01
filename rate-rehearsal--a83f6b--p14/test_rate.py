import unittest
from pathlib import Path

from model import parse, read_json
from engine import analyze
from replay import verify


def example(name):
    return read_json(Path("examples") / (name + ".json"))


class RehearsalTests(unittest.TestCase):
    def test_period(self):
        graph = parse(example("framer"))
        record = analyze(graph)
        self.assertEqual(record["repetitions"], {"Pack": 3, "Frame": 2})
        self.assertEqual(record["firings"], ["Pack", "Pack", "Frame", "Pack", "Frame"])
        self.assertEqual(record["peaks"], {"samples": 4, "credits": 4})
        verify(graph, record)

    def test_blocked(self):
        graph = parse(example("short"))
        record = analyze(graph)
        self.assertEqual(record["status"], "blocked")
        self.assertEqual(record["firings"], ["Pack"])
        self.assertEqual(record["marking"], {"samples": 2, "credits": 1})
        self.assertEqual(record["shortages"]["Pack"], {"credits": 1})
        verify(graph, record)

    def test_inconsistent(self):
        graph = parse(example("conflict"))
        record = analyze(graph)
        self.assertEqual(record["status"], "inconsistent")
        self.assertEqual(len(record["walk"]), 2)
        verify(graph, record)

    def test_tampering(self):
        for name, key, value in [
                ("framer", "peaks", {"samples": 3, "credits": 4}),
                ("framer", "firings", ["Frame"]), ("short", "shortages", {}),
                ("short", "status", "periodic"), ("conflict", "walk", []),
                ("short", "repetitions", {"Pack": 6, "Frame": 4})]:
            with self.subTest(name=name, key=key):
                graph = parse(example(name))
                record = analyze(graph)
                record[key] = value
                with self.assertRaises(ValueError):
                    verify(graph, record)

    def test_disconnected_parallel_and_loop(self):
        raw = example("framer")
        raw["actors"].extend(["Idle", "Loop"])
        raw["channels"].append(dict(raw["channels"][0], name="mirror"))
        raw["channels"].append(dict(name="self", src="Loop", dst="Loop", prod=2, cons=2, initial=2))
        graph = parse(raw)
        record = analyze(graph)
        self.assertEqual(record["repetitions"]["Idle"], 1)
        self.assertEqual(record["peaks"]["self"], 2)
        self.assertEqual(record["peaks"]["mirror"], 4)
        verify(graph, record)
        raw["channels"][-1]["initial"] = 1
        graph = parse(raw)
        record = analyze(graph)
        self.assertEqual(record["shortages"], {"Loop": {"self": 1}})
        verify(graph, record)

    def test_zero_seed(self):
        raw = example("short")
        raw["channels"][1]["initial"] = 0
        graph = parse(raw)
        record = analyze(graph)
        self.assertEqual(record["firings"], [])
        self.assertEqual(record["shortages"], {"Pack": {"credits": 2}, "Frame": {"samples": 3}})
        verify(graph, record)

    def test_invalid(self):
        for key, value in [("prod", 0), ("src", "other"), ("initial", False), ("cons", 1.5)]:
            raw = example("framer")
            raw["channels"][0][key] = value
            with self.assertRaises(ValueError):
                parse(raw)

    def test_limit(self):
        raw = example("framer")
        raw["channels"].pop()
        raw["channels"][0]["prod"] = 1_000_000
        with self.assertRaisesRegex(ValueError, "limit"):
            analyze(parse(raw))


if __name__ == "__main__":
    unittest.main()
