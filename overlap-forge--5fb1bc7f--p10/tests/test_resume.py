import copy
import unittest
from pathlib import Path
from unittest.mock import patch

from checker import verify
from completion import complete, resume
from spec import read_json

ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return read_json(ROOT / "examples" / (name + ".json"))


def capped(inp, **limits):
    return {**inp, "limits": {**inp.get("limits", {}), **limits}}


class ResumeTests(unittest.TestCase):
    def test_every_interruption_agrees_with_uninterrupted_run(self):
        # Each cutoff is a total, including stopping within either rewrite arm.
        for name in ("chain", "containment", "shortlex"):
            orig = example(name)
            full = complete(orig)
            limits = full["input"]["limits"]
            for key in ("new_rules", "peaks", "steps", "rule_length"):
                maximum = (max([len(r["lhs"]) for r in full["rules"]] or [0])
                           if key == "rule_length" else full["used"][key])
                for n in range(maximum):
                    with self.subTest(example=name, budget=key, limit=n):
                        inp = capped(orig, **{key:n})
                        stop = complete(inp)
                        if stop["status"] == "budget":
                            snapshot = copy.deepcopy(stop)
                            continued = resume(stop, {key:limits[key]}, against=inp)
                            self.assertEqual(continued, full)
                            self.assertEqual(stop, snapshot)
                            self.assertEqual(verify(continued, orig)["status"], "closed")

    def test_partial_peak_stays_counted_once_across_many_checkpoints(self):
        inp = example("chain")
        partial = complete(capped(inp, steps=15))
        self.assertEqual(partial["used"], {"new_rules":3, "peaks":21, "steps":15})
        self.assertEqual(partial["rounds"][-1]["visits"][-1]["ends"], ["", "bab"])
        for n in (16, 17, 18):
            partial = resume(partial, {"steps":n})
            self.assertEqual(partial, complete(capped(inp, steps=n)))
            verify(partial)
        self.assertEqual(resume(partial, {"steps":2000}), complete(inp))

    def test_invalid_checkpoints_never_start_production(self):
        inp = example("chain")
        pristine = complete(capped(inp, steps=16))
        for mutation in ("ends","trace","rule","count","missing","cursor"):
            report = copy.deepcopy(pristine)
            last = report["rounds"][-1]["visits"][-1]
            if mutation == "ends":
                last["ends"][1] = ""
            elif mutation == "trace":
                last["traces"][1][0][1] += 1
            elif mutation == "rule":
                report["rules"][-1]["rhs"] = "b"
            elif mutation == "count":
                report["used"]["steps"] = 0
            elif mutation == "missing":
                report["rounds"][-1]["visits"].pop()
            else:
                report["cursor"] = [0, 0, 7]
            with self.subTest(mutation=mutation), patch("completion.advance") as generation:
                with self.assertRaises(ValueError):
                    resume(report, {"steps":2000})
                generation.assert_not_called()

    def test_limits_and_binding(self):
        rep = complete(example("budget"))
        for overrides in ({}, {"new_rules":1}, {"new_rules":12,"peaks":20}, {"new_rules":65},
                          {"new_rules":True}, {"new_rules":12,"bad":1000}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                resume(rep, overrides)
        for bad in (None, {}, [], {"format":"overlap-forge/1"}, complete(example("chain"))):
            with self.assertRaises(ValueError):
                resume(bad, {"new_rules":12})
        with self.assertRaises(ValueError):
            resume(rep, {"new_rules":12}, against=None)
        with self.assertRaises(ValueError):
            resume(rep, {"new_rules":12}, against=example("chain"))
