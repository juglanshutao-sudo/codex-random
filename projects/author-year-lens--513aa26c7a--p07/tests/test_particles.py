import shutil
import unittest

from test_lens import labels, lens, make, person, read
from oracle import reference
from particle_matrix import matrix


class ParticleTests(unittest.TestCase):
    def test_source_evidence_and_affected_neighbor(self):
        books, keys = read("particles"), read("particles-cited")
        report = lens.compare(books, read("particles-revised"), keys, "editor")
        self.assertEqual([r["id"] for r in report["changes"]], ["north", "south"])
        self.assertEqual(report["changes"][0]["edited"], [])
        self.assertEqual(report["changes"][0]["after"], "Boer 2022a")
        self.assertEqual(report["changes"][1]["after"], "Boer 2022b")
        before = report["before"]
        self.assertEqual(labels(before)["plain"], "de Meer 2022")
        self.assertEqual(labels(before)["east"], "d’Arcy 2022")
        self.assertEqual(before["rows"][5]["source"]["author"][0]["non-dropping-particle"], "d'")
        self.assertIn("author[0].dropping-particle", before["rounds"][0]["fields"])
        self.assertIn("author[0].non-dropping-particle", before["rounds"][2]["fields"])

    def test_invalid_particles(self):
        for invalid in (42, "de/van", "-----", ["van"]):
            author = {"family":"Meer", "non-dropping-particle":invalid}
            with self.subTest(value=invalid), self.assertRaisesRegex(ValueError, "author.*non-dropping-particle"):
                lens.analyze([make("a", author)], ["a"], "editor")
        with self.assertRaisesRegex(ValueError, "mutually exclusive"):
            lens.analyze([make("x", {"literal":"Meer","dropping-particle":"de"})], ["x"], "editor")

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc citeproc required")
    def test_matrix_matches_processor(self):
        rows = list(matrix())
        self.assertEqual(len(rows), 544)
        self.assertEqual([row for row in rows if row[2] != row[3]], [])

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc citeproc required")
    def test_added_coauthors_and_joined_particles(self):
        first, tail = person("Fox", "Ava"), person("Rao")
        candidates = [{"family":"Meer","given":given,"dropping-particle":drop,"non-dropping-particle":"van"}
                      for given, drop in (("Jan","de"),("John","der"),("Una","de"))]
        books = [make(str(i), first, name, tail) for i, name in enumerate(candidates)]
        keys = [r["id"] for r in books]
        report = lens.analyze(books, keys, "editor")
        self.assertEqual(labels(report), reference(books, keys, "editor"))
        self.assertEqual(labels(report)["1"], "Fox, John der van Meer, et al. 2021")
        self.assertIn("author[1].dropping-particle", report["rounds"][1]["fields"])

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc citeproc required")
    def test_same_printed_literal_and_personal_coauthors(self):
        books = [make("a", person("Rao"), {"literal":"Meer"}, person("Fox")),
                 make("b", person("Rao"), person("Meer","Jan"), person("Yu"))]
        report = lens.analyze(books, ["a","b"], "editor")
        self.assertEqual(labels(report), reference(books, ["a","b"], "editor"))
        self.assertEqual(labels(report)["a"], "Rao, Meer, et al. 2021a")
