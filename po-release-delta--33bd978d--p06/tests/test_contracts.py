import unittest
from po_catalog import parse
from po_delta import compare
from printf_contract import bindings

HEADER = 'msgid ""\nmsgstr "Language: fr\\nPlural-Forms: nplurals=2; plural=(n > 1);\\n"\n\n'


def cat(body):
    return parse(HEADER + body)


def reviewed(left, right, pot=None):
    return compare(cat(left), cat(right), cat(pot) if pot else None)


def reasons(report, state):
    return [(e['msgid'], e['issue']['code'], e['issue']['slot'], e['blocking'])
            for e in report['events'] if e['state'] == state and e['issue']]


class ReleaseSemantics(unittest.TestCase):
    def test_template_format_authoritative_even_if_both_po_miss_flag(self):
        prev = 'msgid "Deleted %s"\nmsgstr "Supprimé %s"'
        new = prev.replace('Supprimé %s', 'Supprimé %d')
        report = reviewed(prev, new, '#, c-format\nmsgid "Deleted %s"\nmsgstr ""')
        self.assertIn(('Deleted %s','format-argument',0,True), reasons(report,'introduced'))
        self.assertIn(('Deleted %s','template-format-flag-missing',-1,False), reasons(report,'inherited'))

    def test_same_key_fixed_and_introduced_independently(self):
        before = '#, fuzzy\nmsgid "file"\nmsgid_plural "files"\nmsgstr[0] ""\nmsgstr[1] "fichiers"'
        after = before.replace('msgstr[0] ""','msgstr[0] "fichier"').replace('"fichiers"', '""')
        report = reviewed(before, after)
        self.assertIn(('file','fuzzy',-1,False), reasons(report,'inherited'))
        self.assertIn(('file','empty-form',1,True), reasons(report,'introduced'))
        self.assertIn(('file','empty-form',0,False), reasons(report,'fixed'))

    def test_required_removal_gates_without_charging_retirements(self):
        rows = 'msgid "old"\nmsgstr "ancien"\n\nmsgid "required"\nmsgstr "requis"'
        report = reviewed(rows, '', 'msgid "required"\nmsgstr ""')
        self.assertEqual(report['counts']['removed'], 2)
        self.assertEqual(report['counts']['blocking'], 1)
        self.assertEqual(reasons(report,'introduced'), [('required','required-key-missing',-1,True)])

    def test_known_invalid_contract_blocks_unimplemented_extension_advisory(self):
        prev = '#, c-format\nmsgid "%s %d"\nmsgstr "%s %d"'
        bad = prev.replace('msgstr "%s %d"', 'msgstr "%1$s %d"')
        self.assertIn(('%s %d','format-invalid',0,True),reasons(reviewed(prev,bad),'introduced'))
        ext = prev.replace('msgstr "%s %d"', 'msgstr "%m / %s %d"')
        self.assertEqual(reasons(reviewed(prev,ext),'introduced')[0][3], False)

    def test_plural_nonnumeric_omission_blocks(self):
        prev = '#, c-format\nmsgid "%s %d"\nmsgid_plural "%s %d!"\nmsgstr[0] "%s %d"\nmsgstr[1] "%s %d!"'
        good = prev.replace('msgstr[0] "%s %d"', 'msgstr[0] "%s seul"')
        self.assertEqual(reasons(reviewed(prev,good),'introduced')[0][3],False)
        bad = prev.replace('msgstr[0] "%s %d"', 'msgstr[0] "un seul"')
        self.assertIn(('%s %d','format-argument',0,True), reasons(reviewed(prev,bad),'introduced'))

    def test_two_locales_never_compared(self):
        with self.assertRaisesRegex(ValueError,'languages differ'):
            compare(parse(HEADER), parse(HEADER.replace('fr','ru')))


class Syntax(unittest.TestCase):
    def test_empty_context_absence_are_distinct(self):
        catalog = cat('msgctxt ""\nmsgid "May"\nmsgstr "a"\nmsgid "May"\nmsgstr "b"')
        self.assertEqual(set(catalog.entries),{('','May'), (None,'May')})

    def test_comments_obsolete_previous_and_multiline(self):
        catalog = cat('#~ msgid "Old"\n#~ msgstr "Ancien"\n\n#, fuzzy, c-format\n#| msgid "old"\n'
                      'msgid "My "\n"text"\nmsgstr "Arbre\\n"\n"fleur"')
        (item,) = catalog.entries.values()
        self.assertEqual((item.source,item.forms[0]),('My text','Arbre\nfleur'))
        self.assertEqual(item.flags,{'fuzzy','c-format'})

    def test_duplicate_and_malformed_inputs(self):
        for wrong in ['msgid "X"\nmsgstr "Y"\nmsgid "X"\nmsgstr "Z"',
                      'msgid "X"\nmsgstr[0] "Y"', 'msgid "X"\nmsgstr "oops']:
            with self.subTest(wrong=wrong), self.assertRaises(ValueError): cat(wrong)

    def test_dynamic_width_precision_reordering(self):
        self.assertEqual(bindings('%*.*f (%s) %%'), bindings('%4$s: %3$*1$.*2$f %%'))
        self.assertNotEqual(bindings('%lld'),bindings('%d'))
        self.assertEqual(bindings('%1$s %1$s'), bindings('%s'))
        with self.assertRaises(ValueError): bindings('%2$d %d')
        with self.assertRaises(ValueError): bindings('%2$d')

    def test_one_byte_escapes_spanning_lines(self):
        catalog = cat(r'msgid "Caf\303"'+'\n'+r'"\251"'+'\nmsgstr "Café"')
        self.assertIn((None,'Café'),catalog.entries)


class ReleaseGuardrails(unittest.TestCase):
    def test_missing_format_flag_cannot_hide_newly_mistyped_translation(self):
        before = '#, c-format\nmsgid "%s"\nmsgstr "%s"'
        after = 'msgid "%s"\nmsgstr "%d"'
        self.assertIn(('%s','format-argument',0,True), reasons(reviewed(before,after),'introduced'))

    def test_explicit_format_opt_out_without_template_is_respected(self):
        before = '#, c-format\nmsgid "%s"\nmsgstr "%s"'
        after = '#, no-c-format\nmsgid "%s"\nmsgstr "10% ou 20%"'
        self.assertEqual(reviewed(before,after)['counts']['blocking'], 0)

    def test_plain_empty_file_does_not_pass_as_retired_catalog(self):
        with self.assertRaisesRegex(ValueError,'no catalog'):
            parse(' # translator note only\n')

    def test_default_review_and_opt_in_gate(self):
        before = '#, c-format\nmsgid "%s"\nmsgstr "%s"'
        after = before.replace('msgstr "%s"', 'msgstr "%s %m"')
        report = compare(cat(before),cat(after),fail_reviews=True)
        self.assertEqual(report['counts']['blocking'],1)
