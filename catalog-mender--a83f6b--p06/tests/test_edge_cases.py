from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from catalog_mender import inspect_catalog
from po_format import CatalogError, read_entries, serialize
from reconcile import Entry, reconcile


class CatalogEdges(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.file = Path(temp.name) / "test.po"

    def write(self, body):
        self.file.write_text('msgid ""\nmsgstr "Plural-Forms: nplurals=3; plural=n%3;\\n"\n\n' + body)

    def test_sparse_overfull_and_escaped_strings(self):
        self.write(r'''msgid "A\"B"
msgid_plural "more\\"
msgstr[0] "x"
msgstr[4] "spare"
''')
        report = inspect_catalog(self.file)
        item, = report["items"]
        self.assertEqual((item["msgid"], item["msgid_plural"]), ('A"B', 'more\\'))
        self.assertEqual((item["missing"], item["extra"]), ([1, 2], [4]))
        source = Entry('A"B', plural='more\\')
        old = read_entries(self.file)
        merged, _ = reconcile([source], old[1:], 3)
        self.assertEqual(merged[0].translations[4], "spare")

    def test_empty_context_is_distinct_from_absent(self):
        self.write('msgid "On"\nmsgstr "Wł."\nmsgctxt ""\nmsgid "On"\nmsgstr "Czynne"\n')
        entries = read_entries(self.file)
        self.assertEqual([e.context for e in entries[1:]], [None,""])
        self.assertEqual([e.translations[0] for e in entries[1:]], ["Wł.","Czynne"])

    def test_obsolete_previous_and_multiline_survive_two_renders(self):
        self.write('#~| msgid "Bird"\n#~ msgid "Old"\n#~ msgstr "Li\\n"\n#~ "nia"\n')
        parsed = read_entries(self.file)
        self.assertEqual(parsed[1].translations, {0:"Li\nnia"})
        text = serialize(parsed)
        self.assertIn('#~| msgid "Bird"', text)
        self.file.write_text(text)
        self.assertEqual(serialize(read_entries(self.file)), text)

    def test_duplicates_are_rejected(self):
        for bad in ('msgid "a"\nmsgstr "A"\n\nmsgid "a"\nmsgstr "B"\n',
                    'msgid "a"\nmsgid_plural "b"\nmsgstr[0] "A"\nmsgstr[0] "B"\n'):
            with self.subTest(bad=bad):
                self.write(bad)
                with self.assertRaisesRegex(CatalogError, "duplicate"):
                    read_entries(self.file)
