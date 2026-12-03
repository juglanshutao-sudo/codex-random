import copy
import shutil
import unittest

from position_matrix import personal, position_matrix
from test_lens import lens, labels, read
from oracle import reference


class CoauthorPositions(unittest.TestCase):
    def test_external_review_reproduction_and_field_trace(self):
        rows, ids = read("coauthor-particles"), read("coauthor-cited")
        report = lens.analyze(rows, ids, "editor")
        self.assertEqual(labels(report), {"a": "Wu, Jane Meer, et al. 2020",
                                         "b": "Wu, Jan van Meer, et al. 2020"})
        self.assertEqual([s["operation"] for s in report["rounds"]],
                         ["add-author", "given-initials", "given-full"])
        self.assertIn("author[1].non-dropping-particle", report["rounds"][-1]["fields"])
        self.assertEqual(len(report["rounds"][0]["after"]), 2)
        # Changing the second surname's actual family component ends the search
        # at the family-name step in both citations, including the untouched one.
        rows[1]["author"][1] = personal("Jan", "Mar", retained="van")
        impact = lens.compare(read("coauthor-particles"), rows, ids, "editor")
        self.assertEqual(impact["changes"][0]["edited"], [])
        self.assertEqual(impact["changes"][0]["after"], "Wu, Meer, et al. 2020")
        self.assertEqual([s["operation"] for s in impact["after"]["rounds"]], ["add-author"])

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc citeproc required")
    def test_positions_against_citeproc(self):
        comparisons = list(position_matrix())
        self.assertEqual(len(comparisons), 288)
        self.assertEqual([r for r in comparisons if r[-1] != r[-2]], [])

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc citeproc required")
    def test_three_siblings_resolve_at_different_depths(self):
        books = read("coauthor-particles")
        third = copy.deepcopy(books[0])
        third["id"], third["title"] = "c", "c"
        third["author"][1] = personal("Lia", retained="de")
        fourth = copy.deepcopy(books[0])
        fourth["id"], fourth["title"] = "d", "d"
        fourth["author"][1] = personal("Jan", "Mar", retained="van")
        books.extend([third, fourth])
        ids = [b["id"] for b in books]
        final = labels(lens.analyze(books, ids, "editor"))
        self.assertEqual(final, reference(books, ids, "editor"))
        self.assertEqual(final["c"], "Wu, L. de Meer, et al. 2020")
        self.assertEqual(final["d"], "Wu, van Mar, et al. 2020")
