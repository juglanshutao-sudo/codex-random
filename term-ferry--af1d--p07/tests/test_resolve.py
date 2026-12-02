import io
import unittest

from ontology import Ontology, resolve


GRAPH = """format-version: 1.4
data-version: test-r1

[Term]
id: T:A
alt_id: T:old
is_obsolete: true
replaced_by: T:other-old ! alias of T:B
consider: T:suggestion

[Term]
id: T:B
alt_id: T:other-old
is_obsolete: true
replaced_by: T:C

[Term]
id: T:C
name: current

[Term]
id: T:split
is_obsolete: true
replaced_by: T:loop
replaced_by: T:C
replaced_by: T:missing

[Term]
id: T:loop
is_obsolete: true
replaced_by: T:split

[Term]
id: T:advice
is_obsolete: true
consider: T:C

[Term]
id: T:retired
is_obsolete: true
"""


class ResolutionTests(unittest.TestCase):
    def setUp(self):
        self.ontology = Ontology.read(io.StringIO(GRAPH))

    def test_historical_chain_with_secondary_suggestion(self):
        result = resolve(self.ontology, 'T:old')
        self.assertEqual(result['target'], 'T:C')
        self.assertEqual(result['status'], 'migrated')
        self.assertEqual([e['relation'] for e in result['edges'] if e['relation'] != 'consider'],
                         ['alt_id', 'replaced_by', 'alt_id', 'replaced_by'])
        alternate = result['edges'][0]
        self.assertEqual(alternate, {'from': 'T:old', 'relation': 'alt_id', 'to': 'T:A', 'obo_line': 6})
        self.assertEqual(result['suggestions'], ['T:suggestion'])

    def test_branch_retains_cycle_missing_and_live_endpoint(self):
        result = resolve(self.ontology, 'T:split')
        self.assertEqual(result['status'], 'review')
        self.assertIsNone(result['target'])
        self.assertEqual(set(result['reasons']), {'multiple_replacements', 'cycle', 'missing_target'})
        self.assertEqual(result['cycles'], [['T:split', 'T:loop', 'T:split']])
        self.assertEqual(result['endpoints'], ['T:C'])

    def test_direct_stops(self):
        for term, reason in [('T:advice', 'consider_only'), ('T:retired', 'no_replacement'),
                             ('T:X', 'unknown_id'), ('', 'empty_id')]:
            with self.subTest(term=term):
                result = resolve(self.ontology, term)
                self.assertEqual(result['reasons'], [reason])
                self.assertIsNone(result['target'])
        self.assertEqual(resolve(self.ontology, 'T:C')['status'], 'current')
