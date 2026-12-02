import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent


def run(script, *options):
    return subprocess.run([sys.executable, "-B", str(HERE / "workbench.py"), "-", *options],
                          input=script, text=True, capture_output=True)


class WorkbenchTests(unittest.TestCase):
    def test_collection_edits_sweep_and_order(self):
        script = """alloc t a b c ghost
root t a
weak t ghost
entry t b c
entry t a b
gc first
unroot a
gc second
alloc ghost
root ghost
gc third
"""
        p = run(script, "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        first, second, third = json.loads(p.stdout)["collections"]
        self.assertEqual(first["one_pass"]["missed"], ["c"])
        self.assertEqual(first["after"]["weak"], [])
        self.assertEqual(second["live"], ["t"])
        self.assertEqual(second["removed_entries"], [["t", "a", "b"], ["t", "b", "c"]])
        self.assertEqual(third["live"], ["ghost", "t"])
        self.assertEqual(third["after"]["entries"], [])
        human = run(script)
        self.assertEqual(human.returncode, 0)
        self.assertIn("t[b] -> c", human.stdout)
        self.assertIn("weak t -> ghost", human.stdout)

    def test_reference_edits_and_table_replacement(self):
        script = """alloc a b c t
root a
strong a t
weak t c
unweak t c
entry t a b
entry t a c
delete t a
entry t a b
cut a t
gc only
"""
        output = run(script, "--json")
        self.assertEqual(output.returncode, 0, output.stderr)
        report = json.loads(output.stdout)["collections"][0]
        self.assertEqual(report["live"], ["a"])
        self.assertEqual(report["after"]["entries"], [])
        self.assertEqual(report["removed_entries"], [])

    def test_replaced_value_dies_while_live_key_keeps_new_value(self):
        script = "alloc t k old new\nroot t k\nentry t k old\nentry t k new\ngc swap\n"
        p = run(script, "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        result = json.loads(p.stdout)["collections"][0]
        self.assertEqual(result["dead"], ["old"])
        self.assertEqual(result["after"]["entries"], [["t", "k", "new"]])

    def test_dead_key_drops_entry_even_when_value_has_own_root(self):
        p = run("alloc t k v\nroot t v\nentry t k v\ngc independent\n", "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        result = json.loads(p.stdout)["collections"][0]
        self.assertEqual(result["live"], ["t", "v"])
        self.assertEqual(result["removed_entries"], [["t", "k", "v"]])

    def test_invalid_late_edit_has_no_partial_output(self):
        for cmd in ["root ghost", "delete t t", "entry t t", "unroot t", "alloc t", "bad", "alloc #"]:
            p = run("alloc t\nroot t\ngc ok\nunroot t\n" + cmd + "\n")
            with self.subTest(cmd=cmd):
                self.assertEqual(p.returncode, 2)
                self.assertEqual(p.stdout, "")
                self.assertIn("line 5", p.stderr)

    def test_uncollected_edits_and_missing_files(self):
        p = run("alloc x\n")
        self.assertEqual(p.returncode, 2)
        self.assertIn("gc", p.stderr)
        p = subprocess.run([sys.executable, "-B", str(HERE / "workbench.py"), "missing.heap"],
                           cwd=HERE, text=True, capture_output=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("missing.heap", p.stderr)
