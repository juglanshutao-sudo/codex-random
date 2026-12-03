import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.checker import verify
from src.format import assemble, FormatError, Program
from src.machine import run


def sample(name):
    return assemble((ROOT / "examples" / (name + ".asm")).read_text())


class LedgerTest(unittest.TestCase):
    def test_accept_and_replay(self):
        p = sample("track")
        self.assertTrue(verify(p)["accepted"])
        for i in range(3):
            out = run(p, failures={("read", i): "IO"})
            self.assertEqual((out["status"], out["releases"]), ("returned", {1: 1}))

    def test_leak_matches_observed_instruction(self):
        p = sample("leak")
        d = verify(p)["diagnostic"]
        r = run(p, failures={("read", 2): "IO"})
        self.assertEqual((d["code"], d["pc"]), (r["reason"], r["trace"][-1]["pc"]))
        self.assertEqual([n["pc"] for n in d["path"]], [n["pc"] for n in r["trace"]])

    def test_both_join_inputs_replay(self):
        p = sample("join")
        d = verify(p)["diagnostic"]
        for field, choices in [("first_path", "1"), ("second_path", "0")]:
            prefix = [n["pc"] for n in d[field]]
            actual = run(p, choices)["trace"][:len(prefix)]
            self.assertEqual(prefix, [n["pc"] for n in actual])

    def test_nested_handler_fail_precommit(self):
        p = sample("nested")
        self.assertTrue(verify(p)["accepted"])
        for effect, expected_raised in [("Full", ["Full", "Offline"]), ("Offline", ["Offline"]), ("", [])]:
            r = run(p, failures={("archive", 1): effect})
            self.assertEqual([x["raised"] for x in r["trace"] if "raised" in x], expected_raised)
            self.assertEqual(r["releases"], {1: 1})
            self.assertEqual(r["status"], "returned")

    def test_scope_leak(self):
        p = sample("scope")
        self.assertEqual(verify(p)["diagnostic"]["code"], "scope-leak")
        self.assertEqual(run(p, failures={("read", 1): "IO"})["reason"], "scope-leak")

    def test_conservative_constant_branch(self):
        p = sample("conservative")
        self.assertFalse(verify(p)["accepted"])
        self.assertEqual(run(p)["status"], "returned")

    def test_loop_end_and_bound(self):
        p = sample("loop")
        self.assertTrue(verify(p)["accepted"])
        self.assertEqual(run(p, "110")["releases"], {1: 1, 2: 1, 3: 1})
        self.assertEqual(run(p, "111", budget=8)["status"], "step-limit")
        self.assertEqual(verify(assemble("loop:\npush 3\njump loop"))["diagnostic"]["code"], "join")

    def test_terminal_and_typing(self):
        cases = {"double close": ("slot x\nopen x\nclose x\nclose x\nret", "empty-owner"),
                 "postmove": ("slot x\nslot y\nopen x\nmove x y\nread x\nret", "empty-owner"),
                 "return stack": ("push 1\nret", "return-stack"),
                 "unknown effect": ("throw IO", "effect"), "fall off": ("slot x", "fall-off"),
                 "stack type": ("push 1\nbranch end\nend:\nret", "stack"),
                 "scope entry": ("jump middle\nscope inner\nmiddle:\nend inner\nret", "scope-entry")}
        for desc, (src, code) in cases.items():
            with self.subTest(desc=desc):
                self.assertEqual(verify(assemble(src))["diagnostic"]["code"], code)
        self.assertEqual(run(assemble(".throws IO\nthrow IO"))["status"], "escaped")

    def test_malformed_bytecode(self):
        for src in ["jump nope", "scope a\nend b", "slot a\nslot a", "call bad x", "open x"]:
            with self.subTest(src=src), self.assertRaises(FormatError):
                assemble(src)
        for changes in [{"code": [["jump", True]]}, {"catches": [[0, 1, "IO", 1]]}]:
            with self.subTest(changes=changes), self.assertRaises(FormatError):
                Program({**assemble("ret").obj, **changes})

    def test_cli_bytecode_roundtrip(self):
        path = ROOT / "demo/track.ulb"
        result = subprocess.run([sys.executable, str(ROOT / "ledger.py"), "verify", str(path)],
                                capture_output=True, check=True, text=True)
        self.assertTrue(json.loads(result.stdout)["accepted"])
        self.assertEqual(json.loads(path.read_text()), sample("track").obj)


if __name__ == "__main__":
    unittest.main()
