import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class EditingTests(unittest.TestCase):
    def test_quarter_beat_slip_explains_skipped_gate(self):
        self.assertIsNotNone(importlib.util.find_spec('rehearsal'), 'missing saved-session explanations')
        from rehearsal import load_take, explain
        late = explain(load_take(ROOT/'demo/late'), 1)
        self.assertEqual(late['plans'][0]['first_gate'], '4')
        self.assertEqual(late['plans'][0]['latest_request_for_first_gate'], '5/2')
        self.assertEqual(late['plans'][0]['shortfall'], '1/4')
        self.assertEqual(late['plans'][0]['enter'], '8')
        early = explain(load_take(ROOT/'demo/early'), 1)
        self.assertEqual(early['plans'][0]['shortfall'], '0')
        self.assertEqual(early['outcome'], 'entered')

    def test_replacement_missing_route_and_horizon(self):
        from rehearsal import load_take, explain
        take = load_take(ROOT/'demo/rush')
        self.assertEqual(explain(take, 1)['outcome'], 'cancelled')
        self.assertEqual(explain(take, 1)['events'][-1]['by'], 2)
        self.assertEqual(explain(take, 3)['outcome'], 'superseded_deferred')
        self.assertEqual(explain(take, 8)['outcome'], 'no_route')
        self.assertEqual(explain(take, 10)['outcome'], 'waiting_at_end')

class CompareTests(unittest.TestCase):
    def test_stereo_channels_equal_sources_and_first_edit_has_note_witness(self):
        import tempfile
        import wave
        from array import array
        import rehearsal
        self.assertTrue(hasattr(rehearsal,'compare'),'missing aligned musical comparison')
        left=rehearsal.load_take(ROOT/'demo/early')
        right=rehearsal.load_take(ROOT/'demo/late')
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'ab'
            report=rehearsal.compare(left,right,output)
            self.assertEqual(report['common_prefix_frames'],20001)
            self.assertEqual(report['first_pcm_change']['frame'],20001)
            self.assertIn('pickup',[n['role'] for n in report['first_pcm_change']['left_notes']])
            self.assertNotIn('pickup',[n['role'] for n in report['first_pcm_change']['right_notes']])
            with wave.open(str(output/'audition.wav')) as w:
                self.assertEqual((w.getnchannels(),w.getnframes()),(2,128000))
                stereo=array('h',w.readframes(w.getnframes()))
            for i,take in enumerate((left,right)):
                with wave.open(str(take.path/'preview.wav')) as w:
                    source=array('h',w.readframes(w.getnframes()))
                self.assertEqual(source,stereo[i::2])

    def test_identical_audio_and_structural_duration_change(self):
        import tempfile
        import rehearsal
        from cueweave import publish
        left=rehearsal.load_take(ROOT/'demo/early')
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            same=rehearsal.compare(left,left,out/'identical')
            self.assertIsNone(same['first_pcm_change'])
            self.assertEqual(same['common_prefix_frames'],128000)
            publish(left.score,dict(left.trace,end=17),out/'extended')
            right=rehearsal.load_take(out/'extended')
            diff=rehearsal.compare(left,right,out/'different')
            self.assertEqual(diff['right_only_frames'],8000)
            self.assertEqual(diff['left_only_frames'],0)

    def test_later_chord_can_change_gain_before_any_note_edit(self):
        import tempfile
        from copy import deepcopy
        import rehearsal
        from cueweave import publish
        base={'title':'gain control','bpm':120,'start':'S','routes':{},
              'sections':{'S':{'length':4,'pickup':0,'notes':[[0,1,69,'reed',50],[2,1,72,'bell',80]]}}}
        louder=deepcopy(base)
        louder['sections']['S']['notes'].extend([[2,1,72,'bell',80]]*5)
        trace={'end':4,'requests':[]}
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            publish(base,trace,out/'a')
            publish(louder,trace,out/'b')
            diff=rehearsal.compare(rehearsal.load_take(out/'a'),rehearsal.load_take(out/'b'),out/'ab')
        self.assertLess(diff['right']['gain'],diff['left']['gain'])
        witness=diff['first_pcm_change']
        self.assertLess(witness['frame'],16000)
        self.assertEqual(witness['left_notes'],witness['right_notes'])
