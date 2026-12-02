import csv
from pathlib import Path
import tempfile
import unittest

import numpy as np

from calibration import calibrate, rank_shift
from engine import GaussianHMM, fit, infer, viterbi
from records import DECISION_FIELDS, decode, observations, read_model, save_model, write_csv


class Estimation(unittest.TestCase):
    def test_independent_starts_do_not_invent_cross_shift_transitions(self):
        model, stats = fit([[-5.]*4, [5.]*4],2,starts=1,min_sd=.2)
        np.testing.assert_allclose(model.transition,np.eye(2),atol=1e-5)
        np.testing.assert_allclose(model.initial,[.5,.5],atol=1e-9)
        np.testing.assert_allclose(model.variance,[.04,.04],atol=1e-9)
        self.assertTrue(all(np.diff(stats['history'][0]) >= -1e-6))
        with self.assertRaises(ValueError):
            fit([[-5.],[5.]],2)

    def test_long_sequence_and_terminal_singleton(self):
        model = GaussianHMM([.5,.5],[[1.,0.],[0.,1.]],[100.,101.],[.1,.1])
        for x in ([0.],np.linspace(97,104,4000)):
            score, post, pairs = infer(model,x)
            self.assertTrue(np.isfinite(score))
            np.testing.assert_allclose(post.sum(axis=1),np.ones(len(x)),atol=1e-10)
            self.assertAlmostEqual(pairs.sum(),len(x)-1,places=6)
            path = viterbi(model,x)
            self.assertTrue(np.all(path[0] == path))

    def test_invalid_data_and_model(self):
        for data, k in [([],2),([[]],2),([[float('nan')]],1),([[2.,2.]],2)]:
            with self.assertRaises(ValueError):
                fit(data,k)
        with self.assertRaises(ValueError):
            GaussianHMM([.4,.4],[[1.,0.],[0.,1.]],[1.,2.],[1.,2.])


class ReviewFlow(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.model = self.base/'model.json'
        self.data = self.base/'data.csv'
        self.data.write_text('sequence,tick,value\nline A,8,0\nline A,9,1\nline B,0,2\n')
        self.hmm = GaussianHMM([.4,.6],[[.9,.1],[.1,.9]],[0,2],[2,2])
        save_model(self.model,self.hmm,{},{})

    def decoded_rows(self, name):
        with (self.base/name/'points.csv').open() as f:
            return list(csv.DictReader(f))

    def test_review_identity_and_closed_interval(self):
        report = decode(self.model,self.data,self.base/'first',1.)
        first = self.decoded_rows('first')
        path = self.base/'edits.csv'
        row = dict(analysis=report['analysis'],sequence='line A',start=8,end=8,state=1,
                   reviewer='operator',note='shift log')
        write_csv(path,DECISION_FIELDS,[row])
        reviewed = decode(self.model,self.data,self.base/'second',1.,path)
        after = self.decoded_rows('second')
        self.assertEqual(reviewed['reviewed_points'],1)
        self.assertEqual(after[0]['effective'],'1')
        self.assertEqual(after[0]['p0'],first[0]['p0'])
        self.assertEqual(after[0]['viterbi'],first[0]['viterbi'])
        self.assertEqual(first[1:], after[1:])
        with self.assertRaisesRegex(ValueError,'不匹配'):
            decode(self.model,self.data,self.base/'bad',.9,path)
        write_csv(path,DECISION_FIELDS,[row,row])
        with self.assertRaisesRegex(ValueError,'重叠'):
            decode(self.model,self.data,self.base/'bad',1.,path)
        self.assertFalse((self.base/'bad').exists())

    def test_sequence_contract_and_files(self):
        before = self.model.read_bytes()
        model,_ = read_model(self.model)
        expected = infer(self.hmm,[-1.,0.,2.])[1]
        np.testing.assert_array_equal(infer(model,[-1.,0.,2.])[1],expected)
        with self.assertRaises(FileExistsError):
            save_model(self.model,self.hmm,{},{})
        self.assertEqual(before,self.model.read_bytes())
        for value in ['s,0,1\ns,2,2','s,0,NaN','s,0,',',0,5']:
            self.data.write_text('sequence,tick,value\n'+value+'\n')
            with self.assertRaises(ValueError):
                observations(self.data)

    def test_calibrated_ranks_ties_length_and_model(self):
        self.assertEqual(rank_shift(1.,2,[{'n':2,'score':1.},{'n':2,'score':0.}]),(2/3,2))
        self.assertEqual(rank_shift(1.,6,[{'n':2,'score':1.}]),(None,0))
        ref = self.base/'ref.json'
        calibrate(self.model,self.data,ref)
        with self.assertRaisesRegex(ValueError,'独立'):
            decode(self.model,self.data,self.base/'reuse',reference=ref)
        fresh = self.base/'fresh.csv'
        fresh.write_text('sequence,tick,value\nnew,0,1\nnew,1,1\nnew,2,1\n')
        report = decode(self.model,fresh,self.base/'report',reference=ref)
        self.assertIsNone(report['sequences'][0]['distribution_alert'])
        changed_model = self.base/'other.json'
        save_model(changed_model,self.hmm,{},{"different":True})
        with self.assertRaisesRegex(ValueError,'不匹配'):
            decode(changed_model,fresh,self.base/'other',reference=ref)
