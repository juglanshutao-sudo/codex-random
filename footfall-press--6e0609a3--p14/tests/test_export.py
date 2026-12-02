"""Round-trip authored punctuation through a real GFM reader when available."""
import shutil
import string
import subprocess
import unittest
from xml.etree import ElementTree

from press import render
from stanza import Stanza, compose


@unittest.skipUnless(shutil.which("pandoc"), "Pandoc needed for the GFM integration test")
class ExportTests(unittest.TestCase):
    def test_gfm_preserves_text_nodes_and_structure(self):
        for phrase, seed in [
            ("# sound", "deck`a"), ("---", " ``  log` "),
            ("<i>*waves*</i> &amp; [x](https://example.com)", "   "),
            ("1. foot", "```"), ("a  gap   here", "space  inside"),
            (string.punctuation, "<a>&"),
        ]:
            source = {"title": "The *tide* log", "grammar": {},
                      "lexicon": {"w": [{"text": phrase, "stress": "1", "rhyme": "r", "weight": 1}]},
                      "form": {"scheme": "A", "lines": [{"root": "w", "meter": "1"}]}}
            edition = compose(Stanza(source), seed, 1)
            result = subprocess.run(["pandoc", "-f", "gfm", "-t", "html", "--wrap=none"],
                                    input=render(edition), text=True, capture_output=True, check=True)
            root = ElementTree.fromstring("<root>" + result.stdout + "</root>")
            with self.subTest(phrase=phrase, seed=seed):
                self.assertEqual([n.tag for n in root[:4]], ["h1", "p", "h2", "p"])
                self.assertEqual(root[0].text, source["title"])
                self.assertEqual(root[1].find("code").text, seed)
                self.assertEqual("".join(root[1].itertext()), f"Seed {seed} · 1 poem")
                self.assertEqual("".join(root[3].itertext()), edition["poems"][0]["lines"][0]["text"])
