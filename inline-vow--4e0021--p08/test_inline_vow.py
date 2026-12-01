import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from inline_vow import audit, NS

HERE = Path(__file__).resolve().parent


def document(source, target):
    return (f'<xliff xmlns="{NS[1:-1]}" version="2.0" srcLang="en" trgLang="fr"><file id="f">'
            '<unit id="u"><segment id="s"><source>' + source + '</source><target>' + target
            + '</target></segment></unit></file></xliff>').encode()


def one(source, target):
    return audit(document(source, target))['units'][0]


def locked(code, first):
    return f'<ph id="{code}" canDelete="no" canCopy="no" canReorder="{first}"/>'


class AuditTests(unittest.TestCase):
    def test_product_examples_locations_and_repeated_ids(self):
        demo = audit((HERE/'examples/handoff.xlf').read_bytes())
        self.assertEqual(demo['summary'], {'clear': 4, 'review': 0, 'violation': 0})
        self.assertEqual([e['id'] for e in demo['units'][0]['lineage'] if e['action']=='permitted-omission'], ['space'])
        self.assertEqual([e['base'] for e in demo['units'][2]['lineage'] if e['action']=='permitted-copy'], ['label','label'])
        bad = audit((HERE/'examples/needs-attention.xlf').read_bytes())
        self.assertEqual([(u['unit'], d['rule'], d['segment']) for u in bad['units'] for d in u['diagnostics']],
                         [('missing','REQUIRED_MISSING','alarm'), ('copied','COPY_FORBIDDEN','slot'),
                          ('sequence','ORDER_CHANGED','reading'), ('broken','END_LINK','right'),
                          ('pending','NO_TARGET','not-yet')])

    def test_two_locked_groups_all_permutations(self):
        events = {c: locked(c, 'firstNo' if c in 'ac' else 'no') for c in 'abcd'}
        def stream(order):
            return ''.join(events[c] for c in order)
        outcomes = {''.join(p): one(stream('abcd'),stream(p))['status'] for p in itertools.permutations('abcd')}
        self.assertEqual({p for p, status in outcomes.items() if status=='clear'}, {'abcd','cdab'})
        self.assertEqual(outcomes['cbad'], 'violation')
        self.assertEqual(outcomes['acbd'], 'review')

    def test_representation_change_and_isolated_endpoints(self):
        src = '<pc id="b">one</pc><sc id="i" isolated="yes"/><ec id="j" isolated="yes"/>'
        trg = '<ec id="j" isolated="yes"/><sc id="b" canOverlap="no"/>un<ec startRef="b" canOverlap="no"/><sc id="i" isolated="yes"/>'
        self.assertEqual(one(src, trg)['status'], 'clear')

    def test_endpoint_validation(self):
        for target in ('<ec startRef="u"/>','<sc id="u"/>'):
            self.assertEqual(one('', target)['diagnostics'][0]['rule'], 'END_LINK')
        for target in ('<ec id="u"/>','<ec isolated="yes" startRef="u"/>','<ec id="u" startRef="v"/>'):
            self.assertEqual(one('', target)['diagnostics'][0]['rule'], 'ENDPOINT_ID')

    def test_crossing_spans_respect_policy(self):
        pair = '<sc id="a"/><sc id="b"/><ec startRef="a"/><ec startRef="b"/>'
        self.assertEqual(one(pair, pair)['status'], 'clear')
        restricted = pair.replace('id="b"', 'canOverlap="no" id="b"').replace('startRef="b"', 'canOverlap="no" startRef="b"')
        self.assertEqual(one(restricted, restricted)['diagnostics'][0]['rule'], 'OVERLAP')

    def test_segmentation_and_target_order(self):
        raw = (HERE/'examples/handoff.xlf').read_text()
        raw = raw.replace('<target><sc id="em"/>Gardez cette porte</target>', '<target order="2">fermée<ec startRef="em"/>.</target>')
        raw = raw.replace('<target>fermée<ec startRef="em"/>.</target>','<target order="1"><sc id="em"/>Gardez cette porte</target>')
        unit = audit(raw.encode())['units'][1]
        self.assertEqual(unit['diagnostics'][0]['rule'], 'SEGMENT_LINEAGE')
        self.assertEqual([e['segment'] for e in unit['streams']['target']], ['close','open'])
        repeated = raw.replace('<target order="1">','<target order="2">')
        self.assertEqual(audit(repeated.encode())['units'][1]['diagnostics'][0]['rule'], 'TARGET_ORDER')

    def test_reordered_parts_retain_local_ids(self):
        raw = document('<ph id="n"/>', '<ph id="n"/>').decode()
        raw = raw.replace('<target>', '<target order="2">')
        raw = raw.replace('</unit>', '<segment id="t"><source><ph id="m"/></source><target order="1"><ph id="m"/></target></segment></unit>')
        result = audit(raw.encode())['units'][0]
        self.assertEqual(result['status'], 'clear')
        self.assertEqual([e['id'] for e in result['streams']['target']], ['m', 'n'])

    def test_id_namespace_and_hint_changes(self):
        self.assertEqual(one('<ph id="s"/>', '')['diagnostics'][0]['rule'], 'ID_COLLISION')
        self.assertEqual(one('<ph id="a" canDelete="no"/>', '<ph id="a"/>')['diagnostics'][0]['rule'], 'EDIT_HINT_CHANGED')
        first = locked('a', 'firstNo')
        self.assertEqual(one(first, first.replace(' canReorder="firstNo"', ''))['status'], 'clear')

    def test_copy_ambiguity_and_constraints(self):
        for s,t,rule in [
            ('<ph id="a"/>','<ph id="a"/><ph id="new"/>','ADDED_CODE'),
            ('<ph id="a"/>','<ph id="a" copyOf="a"/>','COPY_ID_REUSED'),
            ('<ph id="a"/>','<ph id="x" copyOf="absent"/>','COPY_BASE'),
            ('<ph id="a"/>','<pc id="a"/>','CODE_KIND'),
            ('<ph id="a"/><ph id="a"/>','','DUPLICATE_CODE'),
            ('<ph id="a" dataRef="n"/>','','DATA_REF'),
            ('<ph id="a" canReorder="firstNo"/>','','LOCK_HINTS'),
            ('','<ph xmlns="" id="a"/>','INLINE_OUTSIDE_PROFILE'),
            ('<mrk id="m">x</mrk>','','INLINE_OUTSIDE_PROFILE')]:
            with self.subTest(rule=rule):
                self.assertEqual(one(s,t)['diagnostics'][0]['rule'],rule)

    def test_example_cli_and_input_errors(self):
        args = [sys.executable, str(HERE/'inline_vow.py')]
        proc = subprocess.run(args+[str(HERE/'examples/handoff.xlf'),'--json'], capture_output=True)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(json.loads(proc.stdout)['summary']['clear'], 4)
        proc = subprocess.run(args+[str(HERE/'examples/needs-attention.xlf')], capture_output=True)
        self.assertEqual(proc.returncode, 1)
        for raw in (b'<error>', b'<x/>', '<!DOCTYPE x><x/>'.encode('utf-16')):
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'bad.xlf'
                path.write_bytes(raw)
                proc=subprocess.run(args+[str(path)], capture_output=True)
                self.assertEqual(proc.returncode, 2)
                self.assertNotIn(b'Traceback', proc.stderr)


if __name__ == '__main__':
    unittest.main()
