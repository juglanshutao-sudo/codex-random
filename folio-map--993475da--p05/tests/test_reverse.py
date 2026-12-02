import random
import unittest
from labels import LabelMap, Section, STYLES, longest_roman, suffix

def scan(mapping, label):
    return [page for page in range(1, mapping.pages + 1) if mapping.label(page) == label]

class ReverseLookupTests(unittest.TestCase):
    def test_all_styles_against_page_lookup(self):
        rng = random.Random(993475)
        for case in range(60):
            pages = rng.randint(24, 65)
            points = sorted({1, *rng.sample(range(2, pages + 1), 8)})
            sections = []
            for index, page in enumerate(points):
                style = tuple(STYLES)[(case + index) % len(STYLES)]
                prefix = rng.choice(["", "", "I", "a", "図-", "１"])
                start = 1 if style == "literal" else rng.choice([1, 4, 8, 19, 25, 26, 27, 90, 888])
                sections.append(Section(page, style, prefix, start))
            m = LabelMap(pages, sections)
            labels = {m.label(n) for n in range(1, pages + 1)} | {
                "", "02", "+2", "011", "１２", "IVI", "IIX", "Aa", "AB", "aaB"}
            for label in labels:
                found = [n for first, last in m.find(label) for n in range(first, last + 1)]
                self.assertEqual(found, scan(m, label), (case, label))

    def test_large_literal_and_multiple_adjacent_styles(self):
        n = 10**9
        m = LabelMap(n, [Section(1, "literal", "I"), Section(n-2, "roman-upper"),
                         Section(n-1, "literal", "I"), Section(n, "alpha-upper", "", 9)])
        self.assertEqual(m.find("I"), [[1, n]])
        self.assertEqual(m.find("i"), [])
        self.assertEqual(m.find("I" * 4097), [])

    def test_roman_bound_against_exhaustive(self):
        rng = random.Random(22)
        for _ in range(200):
            lo = rng.randint(1, 5000)
            hi = lo + rng.randint(0, 2200)
            self.assertEqual(longest_roman(lo, hi),
                             max(len(suffix("roman-upper", n)) for n in range(lo, hi + 1)))
