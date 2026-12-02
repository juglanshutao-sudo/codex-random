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

class ScoreOrderEdges(unittest.TestCase):
    def test_a_grace_note_can_start_a_printed_tie_into_its_principal_note(self):
        from ledger import audit
        grace = note(printed='start').replace('<pitch>', '<grace/><pitch>').replace('<duration>2</duration>', '')
        r = audit(score(grace + note(printed='stop')))
        self.assertEqual(r['chains'][0]['status'], 'closed')
        self.assertEqual(r['comparison'][0]['start'], 'P1/m1/n1')

    def test_second_stop_of_unresolved_unison_does_not_become_an_orphan(self):
        from ledger import audit
        r = audit(score(note('start') + note('start',chord=True),note('stop'),note('stop')))
        self.assertEqual([f['code'] for f in r['findings']], ['ambiguous-stop','ambiguous-stop'])
        self.assertEqual(r['findings'][1]['candidates'], ['P1/m1/n1','P1/m1/n2'])
        self.assertFalse(r['comparison'])

    def test_cross_staff_enharmonic_edge_has_explanation_and_time(self):
        from ledger import audit
        r = audit(score(note('start',step='C',alter='1'),
                        note('stop',step='D',alter='-1',staff='2')))
        link = r['chains'][0]['links'][0]
        self.assertEqual(link['pitch_relation'], 'enharmonic')
        self.assertTrue(link['cross_staff'])
        self.assertEqual(link['gap_quarters'], '0')
        self.assertEqual(link['matched_by'], 'sole compatible start')

    def test_repeat_pass_selects_only_requested_sound_markers(self):
        from ledger import audit
        a, b = (note(s, s).replace('<tie type=', '<tie time-only="2, 3" type=') for s in ('start','stop'))
        r1, r2 = audit(score(a,b)), audit(score(a,b),playback_pass=2)
        self.assertEqual([x['status'] for x in r1['comparison']], ['print-only'])
        self.assertEqual([x['status'] for x in r2['comparison']], ['both'])

    def test_staff_transposition_changes_sounding_match(self):
        from ledger import audit
        transpose = '<attributes><transpose number="2"><chromatic>-2</chromatic></transpose></attributes>'
        r = audit(score(transpose + note('start',step='C'), note('stop',step='D',staff='2')))
        self.assertEqual([x['status'] for x in r['chains']], ['closed'])
        self.assertEqual(r['locations']['P1/m2/n1']['sounding_semitone'], '60')

class IndependentReviewCases(unittest.TestCase):
    def test_later_all_staff_transposition_resets_specific_staff(self):
        from ledger import audit
        old = '<attributes><transpose number="2"><chromatic>-2</chromatic></transpose></attributes>'
        reset = '<attributes><transpose><chromatic>0</chromatic></transpose></attributes>'
        r = audit(score(old + note('start', step='D', staff='2'),
                        reset + note('stop', step='C', staff='2')))
        self.assertEqual(r['chains'][0]['status'], 'closed')
        self.assertEqual(r['locations']['P1/m2/n1']['sounding_semitone'], '60')

    def test_ambiguous_identity_preserves_known_endpoint_counts(self):
        from ledger import audit
        for starts, stops, expected in [(2, 1, 'start'), (1, 2, 'stop'), (2, 2, None)]:
            with self.subTest(starts=starts, stops=stops):
                a = ''.join(note('start', chord=i>0) for i in range(starts))
                b = ''.join(note('stop', chord=i>0) for i in range(stops))
                r = audit(score(a, b))
                errors = [f for f in r['findings'] if f['severity']=='error']
                self.assertEqual([f['code'] for f in errors],
                                 ['unmatched-'+expected+'-count'] if expected else [])

    def test_later_ambiguous_groups_cannot_repair_earlier_deficit(self):
        from ledger import audit
        r = audit(score(note('start'), note('stop') + note('stop', chord=True),
                        note('start') + note('start', chord=True), note('stop')))
        errors = [f['code'] for f in r['findings'] if f['severity'] == 'error']
        self.assertCountEqual(errors, ['unmatched-start-count', 'unmatched-stop-count'])
