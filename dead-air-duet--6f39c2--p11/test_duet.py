import copy
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import duet
from make_print import role


class GameTests(unittest.TestCase):
    def setUp(self):
        self.case = duet.load_case(duet.DEFAULT)
        self.demo = duet.read_json(duet.BASE/'demo/last-ferry.json')

    def test_independent_enumeration(self):
        orders = [''.join(p) for p in permutations('ABCDE')]
        a = {p for p in orders if 'BD' in p and p.index('B') < p.index('A')}
        b = {p for p in orders if ('AD' in p or 'DA' in p) and abs(p.index('B') - p.index('C')) == 2}
        left,right = duet.initial(self.case)
        self.assertEqual((set(left),set(right)),(a,b))
        self.assertEqual((len(a),len(b),a&b),(12,8,{'CEBDA'}))

    def test_private_render_uses_only_own_clues_and_ledger(self):
        for idx in (0,1):
            page = role(self.case, idx)
            for cl in self.case['roles'][idx]['clues']:
                self.assertIn(cl['text'],page)
            for cl in self.case['roles'][1-idx]['clues']:
                self.assertNotIn(cl['text'],page)
            changed = copy.deepcopy(self.case)
            changed['roles'][1-idx]['clues'] = []
            self.assertEqual(page,role(changed,idx))

    def test_demo_with_unknown_and_minus_from_paper(self):
        self.demo['telegrams'][1][1] = '−'
        turns,ledgers,result = duet.replay(self.case,self.demo)
        self.assertEqual([t.counts for t in turns],[(12,8),(12,4),(4,4),(4,2),(1,2),(1,1)])
        self.assertEqual(ledgers,(('CEBDA',),('CEBDA',)))
        self.assertEqual(result,'复播成功')

    def test_wrong_ballot_and_unproven_lucky_guess_lose(self):
        self.demo['ballots'][0] = 'ABCDE'
        self.assertEqual(duet.replay(self.case,self.demo)[2],'封存')
        record = {'case':'last-ferry','telegrams':[['AC','?']]*8,'ballots':['CEBDA']*2}
        self.assertEqual(duet.replay(self.case,record)[2],'封存')
        del record['ballots']
        self.assertEqual(duet.replay(self.case,record)[2],'等待交单')

    def test_rejects_wrong_reply_bad_codes_and_turns(self):
        for row in (['AC','+'],['AA','?'],['BA','?'],['ABC','?'],[None,'?'],['AB','x'],[]):
            with self.subTest(row=row),self.assertRaises(ValueError):
                duet.replay(self.case,{'case':'last-ferry','telegrams':[row]})
        for rows in ([['AC','?']]*9,self.demo['telegrams']+[['AB','-']]):
            with self.assertRaises(ValueError):
                duet.replay(self.case,{'case':'last-ferry','telegrams':rows})
        for ballots in (['CEBDA','CEDDD'],None,[]):
            self.demo['ballots'] = ballots
            with self.assertRaises(ValueError):
                duet.replay(self.case,self.demo)

    def test_start_partial_and_ill_timed_seal(self):
        record = {'case':'last-ferry','telegrams':[]}
        self.assertEqual(duet.replay(self.case,record)[2],'进行中')
        with self.assertRaises(ValueError):
            duet.replay(self.case,{**record,'ballots':['CEBDA']*2})

    def test_cli_exit_and_journal_unchanged_on_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'log.json'
            path.write_text('{"case":"last-ferry","telegrams":[["AB","+"]]}')
            before = path.read_bytes()
            proc = subprocess.run([sys.executable,'-B',str(duet.BASE/'duet.py'),'replay',str(path)],capture_output=True,text=True)
            self.assertEqual(proc.returncode,2)
            self.assertEqual(before,path.read_bytes())
            self.assertIn('第 1 封',proc.stderr)
            self.assertNotIn('Traceback',proc.stderr)

    def test_print_cli_rejects_partial_and_lost_walkthrough_before_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            existing = folder/'05-walkthrough.pdf'
            existing.write_bytes(b'previous proof')
            source = folder/'record.json'
            for rows, extra in (([['AC','?']],{}),([['AC','?']]*8,{'ballots':['CEBDA']*2})):
                source.write_text(json.dumps({'case':'last-ferry','telegrams':rows,**extra}))
                result = subprocess.run([sys.executable,'-B',str(duet.BASE/'make_print.py'),
                                         '--record',str(source),'--out',str(folder)],
                                        capture_output=True,text=True)
                self.assertEqual(result.returncode,2)
                self.assertIn('已复播成功的完整记录',result.stderr)
                self.assertNotIn('Traceback',result.stderr)
                self.assertEqual(existing.read_bytes(),b'previous proof')
                self.assertEqual(sorted(x.name for x in folder.iterdir()),['05-walkthrough.pdf','record.json'])

    def test_case_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'case.json'
            for changes in ({'id':'../secret'}, {'roles':[]}, {'budget':True}, {'cylinders':{}},
                            {'roles':[self.case['roles'][0]]*2}):
                path.write_text(json.dumps({**self.case,**changes}))
                with self.assertRaises(ValueError):
                    duet.load_case(path)


if __name__ == '__main__':
    unittest.main()
