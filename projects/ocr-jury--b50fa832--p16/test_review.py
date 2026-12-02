import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def cli(*arguments):
    return subprocess.run([sys.executable, '-B', 'jury.py', *arguments], check=True,
                          text=True, capture_output=True).stdout


class RecoveryTests(unittest.TestCase):
    def test_recover_and_confirm_missing_lines_from_v1_session(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            draft = work/'v1.json'
            record = json.loads(Path('example/draft.json').read_text())
            record['lines'] = [dict(document='lost',line=key,decisions=[],draft='',text='',history=[])
                               for key in ('01','02')]
            draft.write_text(json.dumps(record))
            queue = cli('inspect',draft)
            self.assertEqual(queue.count('REVIEW [no-observations]'),2)
            before = work/'before.tsv'
            cli('export',draft,before)
            with before.open() as f:
                rows = list(csv.DictReader(f,delimiter='\t'))
            self.assertEqual([r['status'] for r in rows], ['needs-review'] * 2)
            restored, done = work/'restored.json',work/'done.json'
            cli('edit',draft,'lost','01',restored,'--text','Seal 17.','--editor','proof',
                '--reason','Read the original crop.')
            self.assertNotIn('lost / 01',cli('inspect',restored))
            cli('edit',restored,'lost','02',done,'--text','','--editor','proof',
                '--reason','Verified blank ruled line.')
            self.assertEqual(cli('inspect',done),'')
            final = work/'final.tsv'
            cli('export',done,final)
            with final.open() as f:
                rows = list(csv.DictReader(f,delimiter='\t'))
            self.assertEqual([(r['text'],r['status']) for r in rows],
                             [('Seal 17.','human-reviewed'),('','human-reviewed')])
            for line in json.loads(done.read_text())['lines']:
                self.assertEqual(line['decisions'],[])
                self.assertEqual(line['history'][0]['before'],'')
                self.assertEqual(line['history'][0]['after'],line['text'])

class AuditTests(unittest.TestCase):
    def test_crop_audit_counts_unobservable_gold_and_legitimate_blank(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory)/'audit.json'
            cli('audit','example/channel.json','corpus/crop-check/lines.tsv',report)
            split = json.loads(report.read_text())['partitions']['test']
            doc = split['documents']['crop-check']
            self.assertEqual(doc,split['pooled'])
            self.assertEqual(doc['accepted_column_coverage'],1)
            self.assertEqual(doc['automatic_line_coverage'],1/3)
            self.assertEqual(doc['unmatched_gold_characters'],17)
            self.assertEqual(doc['review_reasons']['no-observations'],2)
            self.assertEqual(doc['deferred']['wrong_lines'],1)
            self.assertIsNone(doc['deferred_columns']['error_rate'])

    def test_saved_corpus_compatibility_and_two_pass_abstentions(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            exported = work/'v1.tsv'
            cli('export','example/reviewed.json',exported)
            self.assertEqual(exported.read_bytes(),Path('example/corrected.tsv').read_bytes())
            model, report, session = (work/name for name in ('model','audit','session'))
            cli('train','corpus/transcripts.tsv',model,'--sources','gray','unsharp')
            cli('audit',model,'corpus/transcripts.tsv',report)
            splits = json.loads(report.read_text())['partitions']
            self.assertEqual(set(splits),{'calibration','test'})
            self.assertEqual(len(splits['calibration']['documents']),2)
            doc = splits['test']['pooled']
            self.assertEqual(doc['accepted_columns']['columns'],400)
            self.assertEqual(doc['deferred_columns']['columns'],17)
            self.assertEqual(doc['automatic']['lines'] + doc['deferred']['lines'],9)
            self.assertEqual(doc['accepted_columns']['errors'] + doc['deferred_columns']['errors'],5)
            self.assertGreater(doc['review_reasons']['low-support'],0)
            cli('decode',model,'corpus/transcripts.tsv',session)
            queue = cli('inspect',session,'--pending','--document','D11')
            self.assertIn('D11 / ',queue)
            self.assertNotIn('D10 / ',queue)

    def test_all_gap_consensus_deferred_even_with_high_weight(self):
        from review_policy import required_review
        self.assertEqual(required_review([dict(choice='',weight=1)],0),'empty-consensus')
