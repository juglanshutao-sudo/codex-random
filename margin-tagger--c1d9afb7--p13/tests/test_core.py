import unittest
from engine import train, predict, evaluate, fingerprint

class Core(unittest.TestCase):
    def test_timeline(self):
        # First post-update state at token 1: VERB=1, NOUN=-1 on bias.
        # Second token is predicted VERB, corrected to NOUN: bias=0.
        model = train([(['x','y'], ['VERB','NOUN'])], epochs=1)
        self.assertEqual(model['weights']['bias'], {'VERB':0.5,'NOUN':-0.5})

    def test_generalization_and_leakage(self):
        samples = [(['we','fly'],['PRON','VERB']), (['you','fly'],['PRON','VERB'])]
        model = train(samples)
        self.assertEqual([p['tag'] for p in predict(model,['we','fly'])], ['PRON','VERB'])
        test = [(['WE','FLY'], ['PRON','VERB']), (['they','fly'], ['PRON','VERB'])]
        result = evaluate(model, test)
        self.assertEqual(result['excluded_training_overlap'], 1)
        self.assertEqual(result['overall']['n'], 2)
        self.assertEqual(result['oov']['n'], 1)
        self.assertNotEqual(fingerprint(['a','b']),fingerprint(['a b']))
