from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parents[1]


class PublishedScores(unittest.TestCase):
    def test_two_whole_notes_form_two_matching_cross_bar_chains(self):
        from ledger import audit
        report = audit(ET.parse(BASE / 'examples/33b-Spanners-Tie.xml').getroot())
        self.assertEqual([(c['channel'], c['notes'], c['status']) for c in report['chains']], [
            ('sound', ['P1/m1/n1', 'P1/m2/n1'], 'closed'),
            ('print', ['P1/m1/n1', 'P1/m2/n1'], 'closed'),
        ])
        self.assertEqual(report['findings'], [])

def score(*bars):
    division = '<attributes><divisions>2</divisions></attributes>'
    body = ''.join(f'<measure number="{i}">{division if i == 1 else ""}{bar}</measure>'
                   for i, bar in enumerate(bars, 1))
    return ET.fromstring(f'<score-partwise><part id="P1">{body}</part></score-partwise>')


def note(sound='', printed='', step='C', alter='0', voice='1', staff='1', chord=False):
    tags = ''.join(f'<tie type="{mark}"/>' for mark in sound.split())
    marks = ''.join(f'<tied type="{kind}" number="{num}"/>' for kind, num in
                    (mark.split(':') if ':' in mark else (mark, '1') for mark in printed.split()))
    return (f'<note>{"<chord/>" if chord else ""}<pitch><step>{step}</step><alter>{alter}</alter>'
            f'<octave>4</octave></pitch><duration>2</duration>{tags}<voice>{voice}</voice>'
            f'<staff>{staff}</staff><notations>{marks}</notations></note>')


class InterchangeTests(unittest.TestCase):
    def run_score(self, *bars):
        from ledger import audit
        return audit(score(*bars))

    def test_arpeggio_enharmonic_cross_voice_and_let_ring_in_published_score(self):
        from ledger import audit
        r = audit(ET.parse(BASE / 'examples/33k-Tie-Types.xml').getroot())
        self.assertEqual(sum(c['status'] == 'closed' for c in r['chains']), 5)
        self.assertEqual([x['status'] for x in r['comparison']], ['print-only'] * 5)
        self.assertEqual([x['kind'] for x in r['special']], ['let-ring'])
        self.assertTrue(all(x['severity'] == 'review' for x in r['findings']))

    def test_middle_note_joins_chain_and_cross_staff_enharmonic(self):
        r = self.run_score(note('start','start',step='C',alter='1'),
                           note('stop start','stop start',step='D',alter='-1',staff='2'),
                           note('stop','stop',step='D',alter='-1',staff='2'))
        self.assertEqual([len(c['notes']) for c in r['chains']], [3, 3])
        self.assertEqual([row['status'] for row in r['comparison']], ['both','both'])
        self.assertFalse(r['findings'])

    def test_unison_is_ambiguous_and_lists_both_candidate_refs(self):
        r = self.run_score(note('start') + note('start', chord=True), note('stop'))
        a = [f for f in r['findings'] if f['code'] == 'ambiguous-stop']
        self.assertEqual(a[0]['candidates'], ['P1/m1/n1', 'P1/m1/n2'])
        self.assertEqual(r['comparison'], [])

    def test_parallel_unisons_choose_respective_voices_across_reordered_xml(self):
        back = '<backup><duration>2</duration></backup>'
        r = self.run_score(note('start',voice='1') + back + note('start',voice='2'),
                           note('stop',voice='2') + back + note('stop',voice='1'))
        self.assertEqual([c['notes'] for c in r['chains']], [
            ['P1/m1/n1','P1/m2/n2'], ['P1/m1/n2','P1/m2/n1']])

    def test_dangling_ends_are_located_even_on_wrong_pitch(self):
        r = self.run_score(note('start','start'), note('stop','stop',step='D'))
        self.assertEqual(sorted(f['code'] for f in r['findings']),
                         ['dangling-start']*2 + ['orphan-stop']*2)

    def test_one_note_printed_ties_and_continue(self):
        r = self.run_score(note(printed='start stop'),note('start','start'),
                           note(printed='continue'),note('stop','stop'))
        self.assertEqual(r['special'][0]['kind'], 'one-note')
        self.assertEqual(r['chains'][1]['waypoints'], ['P1/m3/n1'])
        self.assertFalse(r['findings'])

    def test_numbered_engraving_ties_disambiguate_parallel_unisons(self):
        r = self.run_score(note(printed='start:1') + note(printed='start:2',chord=True),
                           note(printed='stop:2') + note(printed='stop:1',chord=True))
        self.assertEqual([c['notes'] for c in r['chains']], [
            ['P1/m1/n1','P1/m2/n2'], ['P1/m1/n2','P1/m2/n1']])
