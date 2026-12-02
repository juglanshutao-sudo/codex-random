"""Regression checks for the audited editor workflow, malformed input and certificates."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from audit import audit, prepare, PuzzleError
from cross_slot import main


def load(name):
    return json.loads((ROOT/'examples'/f'{name}.json').read_text())


class Workflow(unittest.TestCase):
    def test_harbor_solution(self):
        r = audit(prepare(load('harbor')),budget=100)
        self.assertEqual(r['duplicate_words_removed'],1)
        self.assertEqual(r['exact']['status'],'completed')
        grid = r['exact']['solution']['grid']
        used = []
        for data in r['slots'].values():
            w = ''.join(grid[y-1][x-1] for y,x in data['cells'])
            self.assertIn(w,data['domain'])
            used.append(w)
        self.assertEqual(len(set(used)),6)

    def test_hall_neighborhood(self):
        r = audit(prepare(load('three-berths')),'fully-checked',100)
        hall = r['matching']['hall']
        self.assertEqual(sorted({w for s in hall['slots'] for w in r['slots'][s]['domain']}),
                         hall['words'])
        self.assertEqual(len(hall['slots'])-len(hall['words']),1)
        self.assertTrue(all(s['domain'] for s in r['slots'].values()))
        self.assertEqual(len(r['diagnostics']),3)

    def test_trace_replay_and_fixed_point(self):
        for name in ('harbor','tidal-locks'):
            r = audit(prepare(load(name)))
            current = {s:set(d['initial']) for s,d in r['slots'].items()}
            for n, step in enumerate(r['propagation'], start=1):
                slot, neighbor = step['slot'],step['neighbor']
                i,j = step['position']-1,step['neighbor_position']-1
                self.assertEqual(step['step'],n)
                self.assertEqual(r['slots'][slot]['cells'][i], step['cell'])
                self.assertEqual(r['slots'][neighbor]['cells'][j], step['cell'])
                support = {w[j] for w in current[neighbor]}
                self.assertEqual(sorted(support),step['supported_letters'])
                self.assertEqual(sorted(w for w in current[slot] if w[i] not in support),
                                 step['removed'])
                current[slot] -= set(step['removed'])
            for slot,d in r['slots'].items():
                self.assertEqual(sorted(current[slot]),d['domain'])
            for c in r['crossings']:
                self.assertEqual({w[c['a_pos']-1] for w in current[c['a']]},
                                 {w[c['b_pos']-1] for w in current[c['b']]})
        self.assertEqual(r['propagation'][0]['cell'],(1,2))
        self.assertEqual(r['propagation'][0]['removed'],['CAT'])

    def test_row_major_starts_and_orphan(self):
        r = audit(prepare({'grid':['..#.', '....', '##.#'], 'words':['AA','AB','AAAA']}),
                  budget=1)
        self.assertEqual(r['slots']['1A']['cells'],[(1,1),(1,2)])
        self.assertEqual(r['slots']['1D']['cells'],[(1,1),(2,1)])
        self.assertEqual(r['slots']['4A']['pattern'],'....')
        r = audit(prepare({'grid':['..#.'],'words':['AB']}), budget=10)
        self.assertEqual(r['orphan_cells'],[(1,4)])
        self.assertEqual(r['exact']['status'],'incomplete-layout')

    def test_counterexample_and_budget(self):
        p = prepare(load('matching-trap'))
        for budget,expected in ((0,'not-requested'), (1,'budget-exhausted'),(200,'inconsistent')):
            r = audit(p,budget=budget)
            self.assertEqual(r['local_status'],'checks-pass')
            self.assertEqual(r['exact']['status'],expected)

    def test_input_validation(self):
        variations = [
            {'grid':['..','.']}, {'grid':['...@']}, {'grid':['#.#']},
            {'words':['ßA']}, {'words':'ABC'}, {'locks':{'8A':'CAT'}},
            {'locks':{'1A':'ORE'}}, {'locks':{'1A':'CUB'}}, {'wrong':False},
            {'words':['A'*32]}, {'title':None}, {'grid':[]},
        ]
        for changes in variations:
            with self.subTest(changes=changes),self.assertRaises(PuzzleError):
                prepare(dict(load('harbor'),**changes))

    def test_session_repair_undo_export_and_reload(self):
        with TemporaryDirectory(dir=ROOT) as folder:
            puzzle = ROOT/'examples'/'tidal-locks.json'
            snapshot, export = Path(folder)/'repaired.json', Path(folder)/'report.json'
            commands = ['badcommand','show 1A','lock 1A ELM','unlock 2D','undo',
                        'unlock 2D','solve 200',f'save "{snapshot}"',f'export "{export}"','quit']
            proc = subprocess.run([sys.executable,str(ROOT/'cross_slot.py'),str(puzzle),'--session'],
                                  input='\n'.join(commands),text=True,capture_output=True)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertEqual(proc.stderr.count('Command rejected'),2)
            self.assertIn('Step 1 @ r1c2',proc.stdout)
            self.assertGreaterEqual(proc.stdout.count('Local checks = inconsistent'),2)
            saved = json.loads(snapshot.read_text())
            self.assertEqual(saved['locks'],{'1A':'CAT'})
            r = json.loads(export.read_text())
            self.assertEqual(r['exact']['solution']['grid'],['CAT','ORE','DEN'])
            self.assertEqual(audit(prepare(saved),budget=200)['exact'],r['exact'])

    def test_external_lexicon_and_export_guards(self):
        with TemporaryDirectory(dir=ROOT) as folder:
            f = Path(folder)/'p.json'
            f.write_text('{"grid":["..."]}')
            words = Path(folder)/'words.txt'
            words.write_text('owl\n\n OWL \n')
            rep = Path(folder)/'report.json'
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                self.assertEqual(main([str(f),'--words',str(words),'--json',str(rep)]),0)
                self.assertEqual(main([str(f),'--words',str(words),'--json',str(words)]),2)
                self.assertEqual(main([str(f),'--solve','-1']),2)
                self.assertEqual(main([str(f),'--words',str(words),'--json',str(Path(folder)/'missing'/'x')]),2)
                f.write_text('[')
                self.assertEqual(main([str(f)]),2)
                self.assertEqual(main([str(Path(folder)/'absent')]),2)
            self.assertEqual(json.loads(rep.read_text())['duplicate_words_removed'],1)
            self.assertEqual(words.read_text(),'owl\n\n OWL \n')


if __name__ == '__main__':
    unittest.main(verbosity=2)
