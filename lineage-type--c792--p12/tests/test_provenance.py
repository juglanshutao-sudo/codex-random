import unittest

from lineage import Problem, diagnostic, principal
from test_limits import amplified


class Provenance(unittest.TestCase):
    def check_origin(self, source, primary, earlier, context=None):
        with self.assertRaises(Problem) as caught:
            principal(source)
        issue = caught.exception
        self.assertEqual((issue.start, issue.end), (source.rindex(primary), source.rindex(primary)+len(primary)))
        start = source.index(earlier, source.index(context) if context else 0)
        notes = [(note.start, note.end) for note in getattr(issue, "related", ())]
        self.assertIn((start, start+len(earlier)), notes)
        return diagnostic("example.lin", source, issue)

    def test_prior_integer_call_imposes_function_domain(self):
        self.check_origin("fun f -> (f 147, f false)", "false", "147")

    def test_captured_alias_points_to_earlier_use(self):
        text = self.check_origin("fun x ->\nlet alias = x in\n(succ alias,\n not alias)",
                                 "alias", "alias", "succ")
        self.assertIn("example.lin:3:7: note:", text)

    def test_named_literal_binding_retains_origin(self):
        self.check_origin("let label = false in succ label", "label", "false")

    def test_noncallable_shares_earlier_constraint(self):
        self.check_origin("fun p -> (succ p, p true)", "p", "p", "succ")

    def test_captured_constraint_survives_fresh_instantiation(self):
        self.check_origin("fun f -> let g = fun y -> (f y,y) in (g true, g 2)", "2", "true")

    def test_consequent_origin_for_branch_mismatch(self):
        self.check_origin("if true then 52 else false", "false", "52")

    def test_fresh_calls_do_not_share_notes_or_types(self):
        self.assertEqual(principal("let id = fun t -> t in (id 1, id true)"), "(Int, Bool)")
        with self.assertRaises(Problem) as caught:
            principal("let id = fun t -> t in (id 1, missing)")
        self.assertFalse(getattr(caught.exception, "related", ()))

    def test_huge_conflicts_retain_their_site_and_kind(self):
        for tail, code, marked in [("not (g14 true)", "type-mismatch", "g14 true"),
                                   ("fst (g14 true) true", "not-callable", "fst (g14 true)")]:
            source = amplified(tail)
            with self.assertRaises(Problem) as caught:
                principal(source)
            issue = caught.exception
            self.assertEqual(issue.code, code)
            self.assertEqual(source[issue.start:issue.end], marked)
