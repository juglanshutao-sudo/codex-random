from pathlib import Path
import unittest
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import returning as desk


class ProofTests(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "examples/last-fare.rw"
        self.spec, self.groups = desk.read_draft(self.path)

    def test_word_owners_share_matching_normalization(self):
        self.spec["variants"] = {"A":["blue  ink"], "B":["BLUE INK"]}
        with self.assertRaisesRegex(ValueError, "already belongs"):
            desk.lexicon(self.spec)

    def test_spaced_alias_is_visible(self):
        self.spec["variants"] = {"A":["blue  ink"]}
        line_number, _ = self.groups["1"][0]
        self.groups["1"][0] = line_number, "Under a spoonful of Blue\tInk!”"
        errors, variants = desk.proof(self.spec, self.groups)
        self.assertFalse(errors)
        self.assertIn("blue ink", variants[0])

    def test_six_rows_and_clean_39_lines(self):
        self.assertEqual(desk.form(), ["ABCDEF", "FAEBDC", "CFDABE", "ECBFAD", "DEACFB", "BDFECA"])
        self.assertEqual(desk.proof(self.spec,self.groups), ([],[]))

    def test_short_wrong_end(self):
        for ending in ["slipper","half-slip","slip2","slip£"]:
            source, _ = self.groups["1"][0]
            self.groups["1"][0] = source, f"sample {ending}"
            errors,_ = desk.proof(self.spec,self.groups)
            self.assertIn("§1.1",errors[0], ending)

    def test_envoi_interior_before_terminal(self):
        source,_ = self.groups["envoi"][0]
        self.groups["envoi"][0] = source, "Some underhand crossing."
        errors,_ = desk.proof(self.spec,self.groups)
        self.assertIn("interior B",errors[0])

    def test_html_language_and_escape(self):
        self.spec.update(lang="fr-CA", title="Le pont <clair>")
        desk.lexicon(self.spec)
        text = desk.edition(self.spec, self.groups, "html")
        self.assertIn('lang="fr-CA"', text)
        self.assertIn('Le pont &lt;clair&gt;', text)

    def test_shared_end_cannot_supply_internal_word(self):
        self.spec["words"][4] = "hand crossing"
        _, line = self.groups["envoi"][0]
        self.groups["envoi"][0] = 49, "One hand crossing."
        errors, _ = desk.proof(self.spec, self.groups)
        self.assertTrue(any("§envoi.1" in s and "interior B" in s for s in errors))

    def test_variant_envoi_route(self):
        self.spec["envoi"] = ["FA", "EB", "DC"]
        self.groups["envoi"] = [(48, "The bell has its slip.”"),
                                (49, "One crossing by hand! ”"),
                                (50, "The light is change.")]
        self.assertEqual(desk.proof(self.spec, self.groups), ([], []))

    def test_restore_keeps_title_layout_and_literal_html(self):
        import tempfile
        spec = dict(self.spec, title="<Early>", variants={"B": ["palm"]})
        self.groups["1"][1] = 6, "  A resting palm."
        copy = desk.edition(spec, self.groups, "txt")
        with tempfile.TemporaryDirectory() as td:
            reading, draft = Path(td) / "read.txt", Path(td) / "new.rw"
            reading.write_text(copy.replace("<Early>", "<Later>"), encoding="utf-8")
            draft.write_text(desk.restore(spec, reading), encoding="utf-8")
            revised, body = desk.read_draft(draft)
        self.assertEqual(revised["title"], "<Later>")
        self.assertEqual(revised["variants"], spec["variants"])
        self.assertEqual(desk.edition(revised, body, "txt"), copy.replace("<Early>", "<Later>"))
        self.assertEqual(len(desk.proof(revised, body)[1]), 1)
