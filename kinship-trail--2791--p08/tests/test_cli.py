import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run([sys.executable, str(ROOT / "kinship.py"), *args],
                          cwd=ROOT, capture_output=True, text=True)


class KinshipTest(unittest.TestCase):
    def result(self, *args):
        proc = run(*args, "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_remarriage_two_distinct_families_and_original_lines(self):
        got = self.result("path", "examples/upstream/remarriage2.ged", "I1", "I2")
        self.assertEqual(got["total_paths"], 2)
        for path, family, lines in zip(got["paths"], ["@F1@", "@F3@"],
                                       [[7, 13, 21, 22], [9, 14, 33, 34]]):
            self.assertEqual(len(path), 1)
            self.assertEqual((path[0]["family"], path[0]["type"]), (family, "partner"))
            self.assertEqual([v["line"] for v in path[0]["evidence"]], lines)

    def test_public_child_edge_and_void_placeholder(self):
        got = self.result("path", "examples/upstream/maximal70-tree1.ged", "I4", "I1")
        edge = got["paths"][0][0]
        self.assertEqual((edge["type"],edge["pedigree"]), ("to_parent","UNSPECIFIED"))
        self.assertEqual([e["line"] for e in edge["evidence"]], [9,11,34,48])
        self.assertEqual(got["diagnostics"], [])

    def test_scope_of_adoption_and_citation(self):
        got = self.result("path","examples/mixed.ged","C","U")["paths"][0][0]
        self.assertEqual(got["pedigree"], "ADOPTED")
        self.assertEqual(got["citations"][0]["title"], "Demonstration adoption register")
        self.assertEqual(got["citations"][0]["page"], "42")
        other = self.result("path","examples/mixed.ged","C","T")["paths"][0][0]
        self.assertEqual(other["pedigree"], "UNSPECIFIED")
        self.assertEqual(other["citations"], [])

    def test_limited_equal_shortest_paths(self):
        got = self.result("path","examples/mixed.ged","SIB","C","--limit","1")
        self.assertEqual((len(got["paths"]),got["total_paths"],got["distance"]), (1,2,2))
        self.assertTrue(got["truncated"])
        self.assertEqual([e["type"] for e in got["paths"][0]], ["to_parent","to_child"])

    def test_zero_disconnected_and_unknown(self):
        self.assertEqual(self.result("path","examples/mixed.ged","Z","Z")["paths"], [[]])
        self.assertEqual(self.result("path","examples/mixed.ged","Z","C")["total_paths"], 0)
        self.assertEqual(run("path","examples/mixed.ged","GHOST","C").returncode, 2)

    def test_broken_links_never_certified(self):
        got = self.result("path","examples/broken.ged","A","B")
        self.assertEqual(got["total_paths"], 0)
        self.assertEqual(sorted((d["code"],d["line"]) for d in got["diagnostics"]),
                         sorted([("missing_reciprocal",5),("missing_reciprocal",12),
                                 ("unresolved",8),("unresolved",13)]))

    def test_audit_and_people_entrypoints(self):
        got = self.result("audit","examples/upstream/pedi-1.ged")
        self.assertEqual((got["people"], got["families"],got["diagnostics"]),(1,1,[]))
        people = self.result("people","examples/mixed.ged")["people"]
        self.assertEqual(people["@C@"],"Lan /Wu/")
        proc = run("path","examples/mixed.ged","C","U")
        self.assertIn("Demonstration adoption register",proc.stdout)
        self.assertIn("42",proc.stdout)


if __name__ == "__main__":
    unittest.main()
