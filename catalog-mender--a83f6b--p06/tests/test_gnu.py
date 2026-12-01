"""Integration with the independent GNU compiler and Python gettext runtime."""
import gettext
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from catalog_mender import refresh
from po_format import read_entries
from test_cli import SOURCE, LOCALE

MSGFMT = os.environ.get("MSGFMT") or shutil.which("msgfmt")
HEADER = ('msgid ""\nmsgstr ""\n"Language: es\\n"\n'
          '"Content-Type: text/plain; charset=UTF-8\\n"\n'
          '"Plural-Forms: nplurals=2; plural=(n != 1);\\n"\n\n')
COUNTER = ('msgctxt "counter"\nmsgid "Spool"\nmsgid_plural "Spools"\n'
           'msgstr[0] "Bobina"\nmsgstr[1] "Bobinas"\n')


@unittest.skipUnless(MSGFMT, "GNU msgfmt required for compiler interoperability checks")
class GnuInteroperability(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name)
        self.template = self.path / "next.pot"
        self.locale = self.path / "es.po"
        self.out = self.path / "out.po"

    def compile(self):
        mo = self.path / "readback.mo"
        result = subprocess.run([MSGFMT, "-o", mo, self.out], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        with mo.open("rb") as stream:
            return gettext.GNUTranslations(stream)

    def test_bundled_product_compiles_and_reopens(self):
        refresh(SOURCE, LOCALE, self.out)
        runtime = self.compile()
        self.assertEqual(runtime.pgettext("action", "Open"), "Otwórz")
        self.assertEqual(runtime.pgettext("status", "Open"), "Otwarte")
        self.assertEqual(runtime.gettext("Archive"), "Archive")
        self.assertEqual(runtime.gettext("Mute alert"), "Mute alert")

    def test_contextual_plural_change_keeps_archive_without_runtime_leak(self):
        self.locale.write_text(HEADER + '# Human note\n#: old.py:2\n' + COUNTER)
        self.template.write_text(HEADER + COUNTER.replace("Spools", "New spools"))
        refresh(self.template, self.locale, self.out)
        runtime = self.compile()
        self.assertEqual(runtime.npgettext("counter", "Spool", "New spools", 2), "New spools")
        archived = [e for e in read_entries(self.out) if e.obsolete]
        self.assertEqual(len(archived), 1)
        self.assertEqual(archived[0].key, ("counter", "Spool", "Spools"))
        self.assertEqual(archived[0].comments, ["# Human note", "#: old.py:2"])
        self.assertEqual(archived[0].translations, {0:"Bobina", 1:"Bobinas"})
        again = self.path / "again.po"
        refresh(self.template, self.out, again)
        self.assertEqual(again.read_bytes(), self.out.read_bytes())

    def test_previous_id_and_flags_compile_with_source_reference(self):
        self.locale.write_text(HEADER + '#, fuzzy\n#| msgid "Ancestor"\nmsgid "Spool"\nmsgstr "Bobina"\n')
        self.template.write_text(HEADER + '#: controls.py:91\nmsgid "Spool"\nmsgstr ""\n')
        refresh(self.template, self.locale, self.out)
        runtime = self.compile()
        self.assertEqual(runtime.gettext("Spool"), "Spool")
        self.assertIn('#: controls.py:91\n#, fuzzy\n#| msgid "Ancestor"\n', self.out.read_text())

    def test_contextual_plural_runtime_selects_each_form(self):
        self.locale.write_text(HEADER + COUNTER)
        self.template.write_text(HEADER + '#: counter.py:12\n' + COUNTER)
        refresh(self.template, self.locale, self.out)
        runtime = self.compile()
        for n, expected in ((1, "Bobina"), (2, "Bobinas")):
            self.assertEqual(runtime.npgettext("counter", "Spool", "Spools", n), expected)
