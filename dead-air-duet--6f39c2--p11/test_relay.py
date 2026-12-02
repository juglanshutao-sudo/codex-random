import copy
import json
from itertools import permutations
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import duet


class RelayTests(unittest.TestCase):
    def test_second_case_is_independently_solvable(self):
        case = duet.load_case(duet.BASE/'cases/paper-storm.json')
        worlds = [''.join(p) for p in permutations('ABCDE')]
        west = {w for w in worlds if 'BE' in w and w.index('A')<w.index('C')}
        east = {w for w in worlds if w.index('B')<w.index('A') and abs(w.index('A')-w.index('D'))==3}
        self.assertEqual(tuple(map(set,duet.initial(case))),(west,east))
        self.assertEqual((len(west),len(east),west&east),(12,12,{'DBEAC'}))
        self.assertEqual(duet.replay(case,duet.read_json(duet.BASE/'demo/paper-storm.json'))[2],'复播成功')

    def test_cue_only_emits_question_and_finishes_both_cases(self):
        with tempfile.TemporaryDirectory() as temp:
            journal = Path(temp)/'live.json'
            for path in sorted((duet.BASE/'cases').glob('*.json')):
                case = duet.load_case(path)
                r = {'case':case['id'],'telegrams':[]}
                for i in range(case['budget']+1):
                    journal.write_text(json.dumps(r))
                    out = subprocess.check_output([sys.executable,'-B',str(duet.BASE/'duet.py'),
                                                   '--case',str(path),'cue',str(journal)],text=True).strip()
                    _,ledgers,_ = duet.replay(case,r)
                    if all(len(ws)==1 for ws in ledgers):
                        self.assertEqual(out,'本局已到封单或结算时刻。')
                        break
                    self.assertRegex(out,r'^下封试问 [A-E]{2}$')
                    q = out[-2:]
                    reply = duet.answer(ledgers[1-i%2],q)
                    r['telegrams'].append([q,reply])
                else:
                    self.fail('cue failed to finish')
                self.assertEqual(len(r['telegrams']),6)

    def test_one_charge_left_is_unrecoverable(self):
        case = duet.load_case(duet.DEFAULT)
        _,ledgers,_ = duet.replay(case,{'case':case['id'],'telegrams':[['AC','?']]*7})
        self.assertIsNone(duet.rescue(ledgers,1,1))
        self.assertIsNotNone(duet.rescue(ledgers,1,5))

    def test_bad_frequency_menu_is_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'case.json'
            case=copy.deepcopy(duet.load_case(duet.DEFAULT))
            case['roles'][0]['focus']=['AB','AB']
            path.write_text(json.dumps(case))
            with self.assertRaisesRegex(ValueError,'参考频点'):
                duet.load_case(path)
