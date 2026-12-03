"""First-order regression cases, search interaction and both term-budget boundaries."""
import unittest
from verify import ROOT, answers, run
from horn import MAX_DEPTH, MAX_NODES

SOURCE = (ROOT / "examples/trees.pl").read_text()
GROW = (ROOT / "examples/grow.pl").read_text()

class FiniteTreeTests(unittest.TestCase):
    def test_compound_cut_preserves_outer(self):
        events = run(SOURCE,"pick(T)")
        self.assertEqual(answers(events), [{"T":"box(red)"},{"T":"tag(gold)"}])
        cut, = [e for e in events if e["kind"] == "cut"]
        self.assertEqual([c.split()[0] for c in cut["kept"]],["C1/K7"])
        self.assertEqual([c.split()[0] for c in cut["removed"]],["C3/K2","C2/K5"])
        self.assertNotIn("bag(blue)", str(cut))

    def test_occurs_check_skips_clause_before_its_cut(self):
        events = run(SOURCE,"route(V,V,T)")
        self.assertEqual(answers(events), [{"V":"_G1","T":"escape"}])
        self.assertEqual(events[0]["occurs_check"][0]["clause"],10)
        self.assertFalse(any(e["kind"] == "cut" for e in events))

    def test_indirect_cycle(self):
        events = run(SOURCE,"link(X,Y),link(Y,X)")
        self.assertEqual(answers(events), [])
        self.assertEqual(events[1]["occurs_check"][0]["scope"],1)

    def test_functor_and_arity_conflicts(self):
        for goal in ["same(node(X),box(Y))","same(node(X),node(Y,Z))","same(node(X),node)"]:
            with self.subTest(goal=goal):
                self.assertEqual(answers(run(SOURCE,goal)), [])

    def test_shared_nested_variable_reification(self):
        self.assertEqual(answers(run(SOURCE,"same(T,pair(X,X)),link(X,Y)")),
                         [{"T":"pair(_G1,_G1)","X":"_G1","Y":"node(_G1)"}])

    def test_input_and_expansion_depth(self):
        def chain(depth):
            return "node("*depth+"a"+")"*depth
        self.assertEqual(answers(run("p(X).",f"p({chain(MAX_DEPTH)})")),[{}])
        with self.assertRaisesRegex(ValueError,"层"):
            run("p(X).",f"p({chain(MAX_DEPTH+1)})")
        events = run(GROW,"chain(T)")
        self.assertEqual(len(answers(events)), MAX_DEPTH+1)
        self.assertIn("层", events[-1]["reason"])
        self.assertEqual(events[-1]["status"],"truncated")

    def test_input_and_expansion_size(self):
        def fan(count):
            return "f("+",".join(["a"]*count)+")"
        self.assertEqual(answers(run("p(X).",f"p({fan(MAX_NODES-1)})")),[{}])
        with self.assertRaisesRegex(ValueError,"节点"):
            run("p(X).",f"p({fan(MAX_NODES)})")
        events = run(GROW,"tree(T)")
        self.assertEqual(len(answers(events)),9)
        self.assertIn("节点",events[-1]["reason"])
        self.assertEqual(events[-1]["status"],"truncated")

if __name__ == "__main__":
    unittest.main(verbosity=2)
