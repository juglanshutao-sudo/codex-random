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

    def test_isolated_endpoint_crossing_permissions(self):
        for kind in ('sc', 'ec'):
            for span_permission in ('yes','no'):
                for endpoint_permission in ('yes','no'):
                    with self.subTest(kind=kind, span=span_permission, endpoint=endpoint_permission):
                        opening = f'<pc id="p" canOverlap="{span_permission}">'
                        orphan = f'<{kind} id="k" isolated="yes" canOverlap="{endpoint_permission}"/>'
                        src = opening + 'Word</pc>' + orphan
                        self.assertEqual(one(src, src)['status'], 'clear')
                        result = one(src, opening + 'Mot' + orphan + '</pc>')
                        if span_permission == endpoint_permission == 'yes':
                            self.assertEqual(result['status'], 'clear')
                        else:
                            d = result['diagnostics'][0]
                            self.assertEqual((d['rule'], d['side'], d['segment'], d['code']),
                                             ('OVERLAP', 'target', 's', 'k'))

    def test_migrated_end_in_different_representation_and_target_order(self):
        op='<sc id="r" canOverlap="no" canDelete="no"/>'
        cl='<ec startRef="r" canOverlap="no" canDelete="no"/>'
        src=f'{op}A'; target='<pc id="r" canDelete="no">B</pc>'
        raw=document(src,target).decode().replace('<target>', '<target order="2">')
        tail=f'<segment id="rest"><source>B{cl}</source><target order="1">A</target></segment>'
        result=audit(raw.replace('</unit>',tail+'</unit>').encode())['units'][0]
        self.assertEqual(result['status'], 'review')
        d=result['diagnostics'][0]
        self.assertEqual((d['rule'],d['segment'],d['code']), ('SEGMENT_LINEAGE','s','r'))
        self.assertIn('rest',d['detail'])
        self.assertEqual(result['lineage'][1]['source'], 'rest')

    def test_copy_cycle_evidence(self):
        for trg, ids in [('<ph id="x" copyOf="x"/>', ['x']),
                         ('<ph id="x" copyOf="y"/><ph id="y" copyOf="x"/>', ['x','y'])]:
            result=one('',trg)
            self.assertEqual(result['status'], 'violation')
            self.assertEqual([d['code'] for d in result['diagnostics'] if d['rule']=='COPY_CYCLE'], ids)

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

    def test_original_data_lineage(self):
        units = audit((HERE/'examples/data-lineage.xlf').read_bytes())['units']
        self.assertEqual([u['status'] for u in units], ['clear','review','review'])
        additions = [row for row in units[0]['lineage'] if row['id'] in ('w2','status')]
        self.assertEqual([(r['action'],r.get('base'),r['role']) for r in additions],
                         [('permitted-data-reuse','weight','open'),('permitted-data-reuse','weight','close'),
                          ('new-data', None, 'placeholder')])
        d = units[1]['diagnostics'][0]
        self.assertEqual((d['rule'],d['candidates'][0]['id'],d['candidates'][0]['can_copy']),
                         ('DATA_REUSE_RESTRICTED','crate','no'))
        d = units[2]['diagnostics'][0]
        self.assertEqual((d['rule'],d['data_refs']), ('DATA_REUSE_AMBIGUOUS',['var']))
        self.assertEqual([(c['id'],c['can_copy']) for c in d['candidates']], [('from','no'),('to','yes')])

    def test_data_signature_keeps_both_ends_and_kind(self):
        data='<originalData><data id="x">X</data><data id="y">Y</data><data id="z">Z</data></originalData>'
        src = '<pc id="a" dataRefStart="x" dataRefEnd="y"/><pc id="b" dataRefStart="y" dataRefEnd="z"/>'
        for extra in ('<pc id="c" dataRefStart="x" dataRefEnd="z"/>', '<ph id="c" dataRef="x"/>'):
            raw = document(src, src+extra).replace(b'<segment',data.encode()+b'<segment',1)
            u = audit(raw)['units'][0]
            self.assertEqual(u['status'], 'review')
            self.assertEqual(u['diagnostics'][0]['rule'], 'DATA_REUSE_UNRESOLVED')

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
