import csv
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from alignment import align, columns, distance
from channel import decode_line, fit, labels, score, selective
from storage import read_rows


class AlignmentTests(unittest.TestCase):
    def test_distance(self):
        self.assertEqual(distance("kitten", "sitting"), 3)
        self.assertEqual(distance("", "two"), 3)
        self.assertEqual(align("aa","a"), [('a',''),('a','a')])

    def test_insertions_between_same_anchors(self):
        self.assertEqual(list(columns(["ab","aXYb","aYb"])),
                         [('a','a','a'),('','X',''),('','Y','Y'),('b','b','b')])

    def test_source_projections_round_trip(self):
        rng = random.Random(723)
        for n in (2,3):
            for _ in range(100):
                inputs = [''.join(rng.choices('aZé .',k=rng.randrange(10))) for _ in range(n)]
                matrix = list(columns(inputs))
                self.assertEqual([''.join(c[i] for c in matrix) for i in range(n)],inputs)
                self.assertTrue(all(any(c) for c in matrix))

    def test_labels_track_deletions_without_emitted_symbols(self):
        d = [{'choice':c} for c in ('','a','','c','')]
        self.assertEqual(labels(d,'0abxc!'), (['0','a','b','c','!'],1))
        self.assertEqual(labels([], 'xy'), ([],2))


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = ['gray','binary','unsharp']
        cls.rows = read_rows('corpus/transcripts.tsv',cls.names,labeled=True)
        cls.model = fit(cls.rows, cls.names)

    def test_unseen_test_labels_cannot_change_model(self):
        poisoned = [dict(r,truth="ignore me",gray="wrong")
                    if r['split']=='test' else r for r in self.rows]
        self.assertEqual(self.model, fit(poisoned, self.names))

    def test_model_learns_source_specific_disagreement(self):
        def learn(flip):
            question = 'ax'*16
            inputs = ['aa'*16,'xx'*16]
            train = dict(document='t',line='1',split='train',truth=question,
                         a=question,b=inputs[1])
            if flip:
                train.update(a=inputs[0], b=question)
            cal = dict(train, document='v',split='calibration')
            model = fit([train,cal],['a','b'])
            d, = decode_line(model,{'a':'a','b':'x'})
            return d['choice']
        self.assertEqual((learn(False),learn(True)), ('a','x'))

    def test_offsets_and_weights(self):
        r = self.rows[0]
        for s in self.names:
            collected = []
            for d in decode_line(self.model,r):
                value,index = d['evidence'][s]
                if value:
                    self.assertEqual(r[s][index],value)
                    collected.append(index)
                self.assertAlmostEqual(sum(d['alternatives'].values()),1)
            self.assertEqual(collected,list(range(len(r[s]))))

    def test_no_acceptance(self):
        self.assertEqual(selective([(1, False)],1.01)['coverage'],0)
        self.assertIsNone(selective([],0)['accepted_error'])

    def test_split_overlap_rejected(self):
        bad = [dict(r,document='D01') for r in self.rows if r['split']=='test']
        with self.assertRaisesRegex(ValueError,'overlap'):
            score(self.model,bad)

    def test_bad_headers_keys_and_line_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'bad.tsv'
            header = 'document\tline\ta\tb\ttruth\tsplit\n'
            for body in ['doc\t1\ta\tb\tx\ttrain\ndoc\t1\ta\tb\tx\ttrain\n',
                         'doc\t1\ta\tb\tx\ttrain\ndoc\t2\ta\tb\tx\ttest\n',
                         'doc\t1\ta\tb\tx\n', 'doc\t1\t'+'b'*513+'\tb\tx\ttrain\n']:
                path.write_text(header+body)
                with self.assertRaises(ValueError):
                    read_rows(path,['a','b'],labeled=True)
            path.write_text('document\tline\ta\ta\n')
            with self.assertRaises(ValueError):
                read_rows(path,['a','b'])


class WorkflowTests(unittest.TestCase):
    def test_real_cli_review_export_and_snapshot_isolation(self):
        def run(*args,check=True):
            return subprocess.run([sys.executable,'-B','jury.py',*args],capture_output=True,
                                  text=True,check=check)
        with tempfile.TemporaryDirectory() as tmp:
            model,draft,edited,out = [Path(tmp)/n for n in ('m','d','e','o')]
            run('train','corpus/transcripts.tsv',model)
            run('decode',model,'example/inbox.tsv',draft)
            old = draft.read_bytes()
            first = run('inspect',draft,'--document','D11','--line','3').stdout
            self.assertIn("unsharp@39='r'",first)
            run('edit',draft,'D11','3',edited,'--text','A corrected line.',
                '--reason','scan checked','--editor','test')
            run('export',edited,out)
            with out.open() as f:
                last = list(csv.DictReader(f,delimiter='\t'))[-1]
            self.assertEqual((last['text'],last['status']),('A corrected line.','human-reviewed'))
            self.assertEqual(json.loads(edited.read_text())['lines'][-1]['history'][0]['editor'],'test')
            self.assertEqual(draft.read_bytes(), old)
            self.assertNotEqual(run('export',edited,draft,check=False).returncode,0)
            self.assertEqual(draft.read_bytes(),old)
