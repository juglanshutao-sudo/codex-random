import importlib.util
import unittest
from fractions import Fraction as F

class ExitTests(unittest.TestCase):
    def test_last_possible_request_keeps_pickup(self):
        spec = importlib.util.find_spec('cueweave')
        self.assertIsNotNone(spec, 'missing transition scheduler')
        from cueweave import earliest
        self.assertEqual(earliest(F(0), 8, [0,4], F(5,2), F(3,2)), 4)
        self.assertEqual(earliest(F(0), 8, [0,4], F(251,100), F(3,2)), 8)
        self.assertEqual(earliest(F(3), 5, [1], F(61,10), F(1,2)), 9)

import json
import tempfile
import subprocess
import sys
import wave
from pathlib import Path


def score_fixture():
    def section(length, pickup, pitch):
        notes = [[0,1,pitch,'bell',75]]
        if pickup:
            notes.insert(0, [str(-F(pickup)),pickup,pitch+2,'reed',65])
        return {'length':length,'pickup':pickup,'notes':notes}
    return {'title':'platform test','bpm':120,'start':'A',
            'sections':{'A':section(8,0,60),'B':section(5,'3/2',67),'C':section(4,0,72)},
            'routes':{'A':{'B':[0,4],'C':[0,4]},'B':{'A':[1],'C':[1]},'C':{'A':[0]}}}


class RehearsalTests(unittest.TestCase):
    def session(self, requests, end=12):
        import cueweave as cw
        self.assertTrue(hasattr(cw,'rehearse'), 'missing rehearsal engine')
        return cw.rehearse(score_fixture(), {'end':end,'requests':requests})

    def test_locked_pickup_defers_then_restarts_local_clock(self):
        result = self.session([[3,'B'],[7,'A'],['15/2','C']])
        self.assertEqual([(str(x['at']),x['section']) for x in result['log'] if x['kind']=='enter'],
                         [('0','A'),('8','B'),('9','C')])
        self.assertEqual([x['request'] for x in result['log'] if x['kind']=='superseded_deferred'],[2])
        pickups=[n for n in result['notes'] if n['role']=='pickup']
        self.assertEqual([(str(n['at']),str(n['end']),n['request']) for n in pickups],[('13/2','8',1)])

    def test_exact_pickup_start_can_be_cancelled(self):
        result=self.session([[3,'B'],['13/2','A']])
        self.assertEqual([x['section'] for x in result['log'] if x['kind']=='enter'],['A'])
        self.assertFalse(any(x['role']=='pickup' for x in result['notes']))

    def test_half_open_end_keeps_partial_pickup(self):
        result=self.session([[3,'B']],end=7)
        self.assertEqual(result['pending']['phase'],'locked')
        self.assertEqual([str(n['end']) for n in result['notes'] if n['role']=='pickup'],['7'])

    def test_same_beat_last_request_precedes_unlocked_transition(self):
        result=self.session([[4,'C'],[4,'A']])
        self.assertEqual([x['section'] for x in result['log'] if x['kind']=='enter'],['A'])

    def test_saved_bundle_reopens_and_bad_input_does_not_publish(self):
        import cueweave as cw
        self.assertTrue(hasattr(cw,'publish'), 'missing bundle exporter')
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)
            score=score_fixture()
            trace={'end':4,'requests':[['5/2','B']]}
            cw.publish(score,trace,target/'first')
            self.assertEqual(json.loads((target/'first/score.json').read_text()),score)
            cw.publish(json.loads((target/'first/score.json').read_text()),
                       json.loads((target/'first/requests.json').read_text()),target/'second')
            self.assertEqual((target/'first/preview.wav').read_bytes(),(target/'second/preview.wav').read_bytes())
            with wave.open(str(target/'first/preview.wav')) as w:
                self.assertEqual((w.getnchannels(),w.getframerate(),w.getnframes()),(1,16000,32000))
            with self.assertRaises(ValueError): cw.publish(score,{'end':1,'requests':[[0,'bogus']]},target/'bad')
            self.assertFalse((target/'bad').exists())

    def test_sound_and_silence_align_to_note_sheet(self):
        import array
        import cueweave as cw
        project=score_fixture()
        project['bpm']=137
        project['sections']['A']['notes']=[['5/7','2/7',69,'bell',80]]
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'pulse'
            cw.publish(project,{'end':2,'requests':[]},target)
            with wave.open(str(target/'preview.wav')) as w:
                pcm=array.array('h',w.readframes(w.getnframes()))
            start=round(F(5,7)*60*16000/137)
            stop=round(F(1)*60*16000/137)
            self.assertFalse(any(pcm[:start]))
            self.assertNotEqual(pcm[start+1],0)
            self.assertTrue(any(pcm[stop-10:stop]))
            self.assertFalse(any(pcm[stop:]))
