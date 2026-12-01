import gettext
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from po_format import read_entries, serialize
from reconcile import Entry
from test_cli import cli
from test_gnu import HEADER, COUNTER, MSGFMT


class RevisionHandoff(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.dir = Path(work.name)
        self.template = self.dir / "current.pot"
        self.source = self.dir / "working.po"
        self.source.write_text(HEADER + '# first handoff\n' + COUNTER)
        self.header = read_entries(self.source)[0]
        self.rev = 0

    def release(self, plural, *options):
        self.rev += 1
        entries = [self.header]
        if plural:
            entries.append(Entry("Spool", context="counter", plural=plural,
                                 translations={0:"",1:""}, comments=["#: controls.py:9"]))
        self.template.write_text(serialize(entries))
        output = self.dir / f"v{self.rev}.po"
        run = cli("refresh", self.template, self.source, "-o", output, *options)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.source = output
        if MSGFMT:
            self.compile_catalog()
        return read_entries(output)

    def compile_catalog(self):
        mo = self.dir / "release.mo"
        compiled = subprocess.run([MSGFMT, "-o", mo, self.source], text=True, capture_output=True)
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        with mo.open("rb") as stream:
            return gettext.GNUTranslations(stream)

    def translate(self, one, many, note):
        contents = read_entries(self.source)
        current = next(e for e in contents if not e.obsolete and e.msgid == "Spool")
        current.translations = {0:one,1:many}
        current.flags = []
        current.comments.insert(0, "# " + note)
        self.source.write_text(serialize(contents))

    def history(self):
        run = cli("history", self.source, "--msgid", "Spool", "--context", "counter", "--json")
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)["archives"]

    def test_rename_remove_revive_and_ambiguous_return(self):
        changed = self.release("Thread spools")
        self.assertFalse(any(changed[1].translations.values()))
        self.translate("Carrete", "Carretes de hilo", "second handoff")
        self.release(None)
        archived = self.history()
        self.assertEqual({row["msgid_plural"] for row in archived}, {"Spools", "Thread spools"})
        self.assertEqual({row["translations"]["1"] for row in archived}, {"Bobinas","Carretes de hilo"})
        no_suggestion_source = self.source
        conservative = self.release("Spools")
        self.assertFalse(any(conservative[1].translations.values()))
        self.source = no_suggestion_source
        revived = self.release("Spools", "--suggest-archived")
        self.assertEqual(revived[1].translations, {0:"Bobina", 1:"Bobinas"})
        self.assertIn("fuzzy", revived[1].flags)
        self.assertIn("# first handoff", revived[1].comments)
        if MSGFMT:
            self.assertEqual(self.compile_catalog().npgettext("counter", "Spool", "Spools", 2), "Spools")
        self.assertEqual(len(self.history()), 2)
        first = self.source.read_bytes()
        self.release("Spools", "--suggest-archived")
        self.assertEqual(self.source.read_bytes(), first)
        self.translate("Bobina de repuesto", "Bobinas de repuesto", "third handoff")
        if MSGFMT:
            self.assertEqual(self.compile_catalog().npgettext("counter", "Spool", "Spools", 2),
                             "Bobinas de repuesto")
        self.release(None)
        conflict = self.release("Spools", "--suggest-archived")
        self.assertFalse(any(conflict[1].translations.values()))
        choices = self.history()
        self.assertEqual(len(choices), 3)
        self.assertEqual({c["translations"]["1"] for c in choices if c["msgid_plural"]=="Spools"},
                         {"Bobinas", "Bobinas de repuesto"})
        self.assertTrue(all(c["context"] == "counter" for c in choices))

    def test_archive_alias_cannot_collide_with_real_source_context(self):
        po = self.dir / "aliases.po"
        real_alias = Entry("Spool", context="catalog-mender.archive/v1/1", translations={0:"X"})
        entries = [self.header, Entry("Spool", translations={0:"Live"}), real_alias,
                   Entry("Spool", translations={0:"Old"}, obsolete=True)]
        po.write_text(serialize(entries))
        self.assertIn('msgctxt "catalog-mender.archive/v1/2"', po.read_text())
        reopened = read_entries(po)
        self.assertIsNone(reopened[-1].context)
        self.assertEqual(reopened[2].context, real_alias.context)
        self.assertEqual(serialize(reopened), po.read_text())
