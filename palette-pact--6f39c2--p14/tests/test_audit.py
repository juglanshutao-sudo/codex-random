import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from palette import parse, solve
from verify import BudgetExceeded, audit
from evidence.components import graph, tied_star


def example(name):
    return json.loads((ROOT / "examples" / name).read_text())


class AuditTests(unittest.TestCase):
    def test_independent_components_budget_and_ties(self):
        tokens, edges = parse(graph(12))
        result = solve(tokens, edges)
        self.assertEqual(audit(tokens, edges, result, 48)["enumerated_assignments"], 48)
        with self.assertRaises(BudgetExceeded):
            audit(tokens, edges, result, 47)
        # Flip the equal-cost optimum of a pair; all local edge checks still pass.
        bad = copy.deepcopy(result)
        a, b = edges[0].a, edges[0].b
        bad["colors"][a], bad["colors"][b] = bad["colors"][b], bad["colors"][a]
        with self.assertRaisesRegex(ValueError, "canonical optimum"):
            audit(tokens, edges, bad, 48)
        self.assertEqual(solve(*parse(tied_star(12)))["full_graph_nodes"], 26)

    def test_reject_modified_evidence(self):
        tokens, edges = parse(example("counter.json"))
        result = solve(tokens, edges)
        for field, value in [("before", "3"), ("after", "20"), ("id", "other"), ("pass", False),
                             ("required", "1"), ("before", "NaN")]:
            bad = copy.deepcopy(result)
            bad["edges"][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                audit(tokens, edges, bad, 100)
        bad = dict(result, cost=result["cost"] + 1)
        with self.assertRaisesRegex(ValueError, "cost"):
            audit(tokens, edges, bad, 100)

    def test_conflict_and_budget_for_other_components(self):
        theme = example("odd-cycle.json")
        theme["tokens"].update(graph(12)["tokens"])
        theme["edges"].extend(graph(12)["edges"])
        tokens, edges = parse(theme)
        result = solve(tokens, edges)
        self.assertEqual(audit(tokens, edges, result, 8)["verified"], "infeasible")
        bad = copy.deepcopy(result)
        bad["deletion_witnesses"][result["conflict"][0]]["a"] = "#445544"
        with self.assertRaisesRegex(ValueError, "domain"):
            audit(tokens, edges, bad, 8)
        bad = copy.deepcopy(result)
        bad["deletion_witnesses"][result["conflict"][0]]["c"] = bad["deletion_witnesses"][result["conflict"][0]]["a"]
        with self.assertRaisesRegex(ValueError, "witness"):
            audit(tokens, edges, bad, 8)

    def test_cli_budget_then_tamper(self):
        base = [sys.executable, "-B", str(ROOT/"verify.py"), str(ROOT/"examples"/"counter.json")]
        r = subprocess.run(base + [str(ROOT/"examples"/"counter.result.json"), "--limit","1"],
                           capture_output=True)
        self.assertEqual(r.returncode, 3)
        self.assertIn(b"unverified", r.stderr)
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "bad.json"
            obj = example("counter.result.json")
            obj["colors"]["stamp"] = "invalid"
            p.write_text(json.dumps(obj))
            r = subprocess.run(base+[str(p)], capture_output=True)
            self.assertEqual(r.returncode, 2)
            self.assertNotIn(b"Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
