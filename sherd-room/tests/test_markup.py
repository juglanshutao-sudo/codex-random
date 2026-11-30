"""A duplicate SVG symbol ID once swallowed the next-fragment button's events."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import unittest


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.icons = set()
        self.references = set()

    def handle_starttag(self, name, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
            if name == "symbol":
                self.icons.add(attrs["id"])
        if name == "use":
            self.references.add(attrs["href"].removeprefix("#"))


class MarkupTest(unittest.TestCase):
    def test_document_ids_and_icon_references(self):
        parsed = Markup()
        source = Path(__file__).resolve().parents[1] / "index.html"
        parsed.feed(source.read_text(encoding="utf-8"))
        duplicates = {key for key, count in Counter(parsed.ids).items() if count > 1}
        self.assertEqual(duplicates, set())
        self.assertEqual(parsed.references - parsed.icons, set())


if __name__ == "__main__":
    unittest.main()
