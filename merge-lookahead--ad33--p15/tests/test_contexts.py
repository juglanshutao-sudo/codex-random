import json
from pathlib import Path
import unittest
import subprocess
import sys
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mirror import Machine, Grammar


def classic_with_prefix(*extra):
    grammar = json.loads((ROOT/"examples/classic.json").read_text())
    for _, rhs in grammar["rules"][:4]:
        rhs.insert(0, "Z")
    grammar["rules"].extend(extra)
    return Machine(Grammar(grammar))


class ContextTests(unittest.TestCase):
    def test_nullable_prefix(self):
        machine = classic_with_prefix(["Z", []])
        for cell in machine.report()["conflicts"]["lalr"]:
            for ctx in cell["contexts"]:
                replay = ctx["replay"]
                self.assertEqual(ctx["symbols"][0], "Z")
                self.assertNotIn("Z", replay["prefix"])
                self.assertEqual(replay["status"], "verified")
                self.assertEqual(replay["steps"][0]["kind"], "reduce")
                self.assertEqual(ctx["canonical_states"], replay["stack"])

    def test_unproductive_path(self):
        machine = classic_with_prefix(["Z", ["Z"]])
        contexts = [ctx for c in machine.report()["conflicts"]["lalr"] for ctx in c["contexts"]]
        self.assertTrue(contexts)
        for ctx in contexts:
            self.assertEqual(ctx["replay"], {"status":"unproductive_path", "symbols":["Z"]})

    def test_earlier_conflict(self):
        machine = classic_with_prefix(["Z", []], ["Z", ["D"]], ["D", []])
        for c in machine.report()["conflicts"]["lalr"]:
            for ctx in c["contexts"]:
                expected = "earlier_conflict" if c["token"] in ("d","e") else "verified"
                self.assertEqual(ctx["replay"]["status"], expected)

    def test_replay_cli(self):
        cases = [(9, "d", ["b","c"], [], 0, "verified"),
                 (9, "d", ["a","c"], [], 1, "target_missed"),
                 (9, "d", ["b","c"], ["--max-witness-steps","1"], 3, "step_budget"),
                 (9, "d", ["b","c"], ["--max-witness-tokens","1"], 3, None),
                 (9999, "d", ["b","c"], [], 2, None)]
        for source, look, toks, opts, expected_code, expected_status in cases:
            args = [str(ROOT/"mirror.py"), str(ROOT/"examples/classic.json"), *opts,
                    "--replay-source", str(source), "--lookahead", look, "--tokens", *toks]
            for mode in ([], ["-OO"]):
                proc = subprocess.run([sys.executable,"-B",*mode,*args], capture_output=True, text=True)
                self.assertEqual(proc.returncode, expected_code, proc)
                if expected_status:
                    self.assertEqual(json.loads(proc.stdout)["status"], expected_status)

    def test_budgets(self):
        machine = classic_with_prefix(["Z", []])
        for opts, status in [(dict(token_limit=1), "token_budget"), (dict(step_limit=0), "step_budget")]:
            cells = machine.report(**opts)["conflicts"]["lalr"]
            self.assertTrue(cells)
            self.assertTrue(all(ctx["replay"]["status"] == status for c in cells for ctx in c["contexts"]))


def transitions(state):
    return {e.get("symbol"):int(e.get("state")) for e in state.findall(".//transition")}


def path(states, symbols):
    trail = [0]
    for sym in symbols:
        trail.append(transitions(states[trail[-1]])[sym])
    return trail


def actions(state, token):
    choices = [("shift",int(e.get("state"))) for e in state.findall(".//transition[@type='shift']")
               if e.get("symbol") == token]
    choices += [("reduce",int(e.get("rule"))) for e in state.findall(".//reduction")
                if e.get("symbol") == token and e.get("rule") != "accept"]
    return choices


class BisonReplayTests(unittest.TestCase):
    def test_reference_paths_and_actions(self):
        # Work from saved Bison XML (the separate oracle command regenerates it).
        counts = {}
        for name in ("classic","dangling","declaration"):
            machine = Machine(Grammar(json.loads((ROOT/"examples"/(name+".json")).read_text())))
            doc = machine.report()
            ref = {}
            for mode, cfg in (("canonical","canonical-lr"), ("lalr","lalr")):
                base = ROOT/"evidence"/("v3" if name == "declaration" else "bison")
                xml = base/(name+"-"+cfg)/"states.xml"
                ref[mode] = {int(e.get("number")):e for e in ET.parse(xml).findall(".//automaton/state")}
            count = 0
            for mode, cells in doc["conflicts"].items():
                for cell in cells:
                    for ctx in cell["contexts"]:
                        count += 1
                        symbols = ctx["symbols"]
                        for edges, key in ((machine.edges,"canonical_states"),(machine.merged_edges,"lalr_states")):
                            walk = [0]
                            for sym in symbols:
                                walk.append(edges[walk[-1]][sym])
                            self.assertEqual(ctx[key], walk)
                        dest = path(ref[mode], symbols)[-1]
                        choices = actions(ref[mode][dest], cell["token"])
                        for i in ctx["actions"]:
                            a = cell["actions"][i]
                            if a["kind"] == "reduce":
                                self.assertIn(("reduce",a["value"]), choices)
                            else:
                                self.assertIn("shift",[k for k,_ in choices])

                        # Replay the printed token prefix on Bison canonical actions.
                        replay = ctx["replay"]
                        self.assertEqual(replay["status"], "verified")
                        stack, pos = [0], 0
                        stream = replay["prefix"] + [replay["lookahead"]]
                        for step in replay["steps"]:
                            opts = actions(ref["canonical"][stack[-1]], stream[pos])
                            self.assertEqual(len(opts), 1)
                            kind, value = opts[0]
                            self.assertEqual((kind, pos, stream[pos]), (step["kind"],step["position"],step["lookahead"]))
                            if kind == "shift":
                                stack.append(value)
                                pos += 1
                            else:
                                self.assertEqual(value, step["value"])
                                lhs, rhs = machine.g.rules[value]
                                if rhs:
                                    del stack[-len(rhs):]
                                stack.append(transitions(ref["canonical"][stack[-1]])[lhs])
                        self.assertEqual(pos, len(replay["prefix"]))
                        self.assertEqual(stack, path(ref["canonical"], symbols))
                        source_choices = actions(ref["canonical"][stack[-1]], cell["token"])
                        for i in ctx["actions"]:
                            action = cell["actions"][i]
                            self.assertIn(action["kind"], [k for k,_ in source_choices])
                            if action["kind"] == "reduce":
                                self.assertIn(("reduce",action["value"]), source_choices)
            counts[name] = count
        self.assertEqual(counts, {"classic":4, "dangling":3, "declaration":2})


if __name__ == "__main__":
    unittest.main(verbosity=2)
