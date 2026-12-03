import unittest
from pathlib import Path
import json

from seats import D, audit, quantity

EXAMPLES = Path(__file__).parent / "examples"
HEAD = (EXAMPLES / "paired.cif").read_text().split("C11")[0]


def run_rows(rows, plan=None):
    return audit(HEAD + rows, plan)["blocks"][0]


def first(rows, plan=None):
    return run_rows(rows, plan)["assemblies"][0]


class AuditTests(unittest.TestCase):
    def test_empty_block_relations(self):
        text = "data_metadata\n_title example\n" + HEAD + "C 1 . ."
        for rule in ({"assignments": {"C": ["A","1"]}}, {"complete":{"A":["1","2"]}}):
            with self.assertRaisesRegex(ValueError, "metadata.*without atom_site rows"):
                audit(text, {"metadata":rule})
        self.assertFalse(audit(text, {"metadata":{}})["needs_review"])

    def test_dictionary_default_and_markers(self):
        a, b = audit((EXAMPLES / "omitted-and-unknown.cif").read_text())["blocks"]
        self.assertEqual(a["defaulted_occupancies"], [{"label":"C1", "line":5}])
        self.assertEqual(a["ordered_full_count"], 1)
        self.assertEqual(b["ordered_full_count"], 1)
        self.assertEqual([s["occupancy_source"] for s in b["unresolved_sites"]], ["unknown", "inapplicable"])
        self.assertEqual(b["defaulted_occupancies"], [])
        text = "data_x\nloop_\n_atom_site.label\n_atom_site.disorder_assembly\n_atom_site.disorder_group\nC A 1\nN A 2"
        group = audit(text)["blocks"][0]["assemblies"][0]
        self.assertEqual(group["status"], "overfilled")
        s = group["groups"][0]["sites"][0]
        self.assertIsNone(s["occupancy"])
        self.assertEqual(s["effective_occupancy"], "1.0")
        self.assertNotIn("occupancy", s["field_lines"])

    def test_reference_structure(self):
        report = audit((EXAMPLES / "mw2156-block1-sites.cif").read_text())
        b = report["blocks"][0]
        self.assertEqual((b["site_count"], b["ordered_full_count"]), (36, 19))
        self.assertEqual(b["full_sites_without_group"][0]["label"], "Ir1")
        a = b["assemblies"][0]
        self.assertEqual([len(g["sites"]) for g in a["groups"]], [8, 8])
        self.assertTrue(all(g["status"] == "different_values_overlapping_su" for g in a["groups"]))
        self.assertIsNone(a["total"])
        self.assertIn(("C9A", 244), [(s["label"], s["line"]) for s in a["groups"][0]["sites"]])

    def test_constrained_joint_band(self):
        real = audit((EXAMPLES / "mw2156-block1-sites.cif").read_text())["blocks"][0]["assemblies"][0]
        self.assertEqual(real["joint_band"], {"low":"0.992", "high":"1.008", "contains_one":True})
        self.assertIsNone(real["total"])
        band = real["groups"][0]["common_band"]
        self.assertEqual(band["lower_witness"]["line"], 244)
        self.assertEqual(band["upper_witness"]["line"], 232)
        apart = first("C .5 A 1\nH .7 A 1\nO .5 A 2")
        self.assertFalse(apart["groups"][0]["common_band"]["nonempty"])
        self.assertIsNone(apart["joint_band"])
        for r in ("C .4 A 1\nH .3 A -2", "C .4 A 1\nH .6 A ?", "C .4 A 1\nH ? A 2"):
            self.assertIsNone(first(r)["joint_band"])
        a = first("C .40(3) A 1\nH .42(3) A 1\nO .40(1) A 2")
        self.assertFalse(a["joint_band"]["contains_one"])
        self.assertEqual((D(a["joint_band"]["low"]),D(a["joint_band"]["high"])), (D(".78"),D(".84")))

    def test_each_group_once(self):
        a = audit((EXAMPLES / "paired.cif").read_text())["blocks"][0]["assemblies"][0]
        self.assertEqual((D(a["total"]), D(a["sum_su_envelope"])), (1, D(".008")))

    def test_nominal_mismatch_with_and_without_overlap(self):
        for occ, expected in [(".54(3)", "different_values_overlapping_su"), (".6", "different_values")]:
            a = first(f"C .5(2) A 1\nH {occ} A 1\nO .5 A 2".replace(".5(2)", ".50(2)"))
            self.assertEqual(a["groups"][0]["status"], expected)
            self.assertIsNone(a["total"])

    def test_invalid_or_unknown_occupancy(self):
        for token in ("1.01", "-.2", ".", "?", "NaN", "()", ".5(2)(1)"):
            a = first(f"C {token} A 1\nH .5 A 2")
            self.assertEqual(a["groups"][0]["status"], "unknown_or_invalid_occupancy")
            self.assertIsNone(a["total"])

    def test_short_excess_and_uncertainty(self):
        for v, expected in [(".2", "review_possible_vacancy_or_missing_group"), (".9", "overfilled"),
                            (".4995", "observed_sum_near_one"), (".47(4)", "review_uncertainty")]:
            self.assertEqual(first(f"C .5 A 1\nN {v} A 2")["status"], expected)

    def test_closure_requires_matching_declared_group_set(self):
        plan = {"teaching": {"complete": {"A": ["1", "2"]}}}
        self.assertEqual(first("C .2 A 1\nO .6 A 2", plan)["status"], "underfilled")
        self.assertIn("declared_groups_do_not_match_observed",
                      first("C .4 A 1\nO .6 A 3", plan)["reasons"])

    def test_special_position_and_single_group(self):
        self.assertIn("special_position_needs_symmetry", first("C .5 A -1\nO .5 A 2")["reasons"])
        self.assertIn("fewer_than_two_groups", first("C .5 A 1")["reasons"])

    def test_relation_overlay(self):
        text = (EXAMPLES / "partial.cif").read_text()
        self.assertEqual(len(audit(text)["blocks"][0]["unresolved_sites"]), 2)
        plan = json.loads((EXAMPLES / "solvent-relations.json").read_text())
        a = audit(text, plan)["blocks"][0]["assemblies"][0]
        self.assertEqual(a["status"], "underfilled")
        self.assertEqual(a["groups"][0]["sites"][0]["assembly"], "?")

    def test_dangling_overrides_and_duplicate_labels(self):
        for plan in [{"bad": {}}, {"teaching": {"assignments": {"Q": ["B", "1"]}}},
                     {"teaching": {"assignments": {"C": ["B", "1"]}}}]:
            with self.assertRaises(ValueError):
                run_rows("C 0.5 A 1\nO 0.5 A 2", plan)
        self.assertIsNone(first("C 0.5 A 1\nC 0.5 A 2")["total"])

    def test_blocks_lines_and_tokens(self):
        text = "# sample\ndata_b\n_note\n;\nloop_\n_atom_site_label\n;\n"+HEAD.replace("teaching", "c")
        b = audit(text+"'A 1'\n.4 A 1 # note\n'loop_' .6 A 2")["blocks"][0]
        self.assertEqual(b["name"], "c")
        s = b["assemblies"][0]["groups"][0]["sites"][0]
        self.assertEqual(s["line"]+1, s["field_lines"]["occupancy"])
        blocks = audit(HEAD+"C .4 A 1\nO .6 A 2\n"+HEAD.replace("teaching","d")+"C .7 A 1\nO .5 A 2")["blocks"]
        self.assertEqual([b["assemblies"][0]["status"] for b in blocks], ["observed_sum_near_one","overfilled"])

    def test_orphans_and_incomplete_loops(self):
        self.assertEqual(run_rows("C .5 . 1")["unresolved_sites"][0]["reason"], "group_without_assembly")
        a = first("C .4 A 1\nO .6 A 2\nN .1 A ?")
        self.assertIsNone(a["total"])
        for text in ("C .5 A", "'unterminated", "C .4 A 1\n;\ntext"):
            with self.assertRaises(ValueError):
                run_rows(text)
        with self.assertRaises(ValueError):
            audit("#\\#CIF_2.0\n"+HEAD)

    def test_scale_and_independent_assemblies(self):
        self.assertEqual(quantity("4.12(5)e-1"), (D(".412"), D(".005")))
        self.assertEqual(quantity("4.12e-1(5)"), (D(".412"), D(".005")))
        b = run_rows("C .3 B 1\nH .7 B 2\nN .2 A 1\nO .8 A 2")
        self.assertEqual([D(a["total"]) for a in b["assemblies"]], [1, 1])


if __name__ == "__main__":
    unittest.main()
