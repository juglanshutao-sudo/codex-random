import unittest
from capsule_links import FolioError, Target, read_origin, resolve


class CapsuleLinks(unittest.TestCase):
    origin = read_origin("gemini://capsule.example")
    catalog = {"night/index.gmi": Target("p1.xhtml", {"月相"}),
               "post 2.gmi": Target("p2.xhtml", {"entry"}),
               "index.gmi": Target("p3.xhtml", set())}

    def link(self, text):
        return resolve(text, "night/index.gmi", self.origin, self.catalog)

    def test_capsule_links(self):
        cases = {
            "../post%202.gmi#entry": "p2.xhtml#entry",
            "#%E6%9C%88%E7%9B%B8": "p1.xhtml#%E6%9C%88%E7%9B%B8",
            "/night/": "p1.xhtml", ".": "p1.xhtml", "..": "p3.xhtml",
            "gemini://CAPSULE.example:1965": "p3.xhtml",
            "//capsule.example/night/": "p1.xhtml",
            "gemini://elsewhere.example/x?x": "gemini://elsewhere.example/x?x",
            "https://example.org/?a=1&b=2": "https://example.org/?a=1&b=2",
        }
        for url, expected in cases.items():
            with self.subTest(url=url):
                self.assertEqual(self.link(url), expected)

    def test_unresolved_links(self):
        for url in ["#unknown", "../other.gmi", "/post%202.gmi?x", "%2ffake", "%f0", "%sk", "file:///foo"]:
            with self.subTest(url=url), self.assertRaises(FolioError):
                self.link(url)


if __name__ == "__main__":
    unittest.main()
