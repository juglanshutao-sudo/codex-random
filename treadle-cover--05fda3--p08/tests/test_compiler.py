from itertools import combinations, product
import csv
import json
from pathlib import Path
import tempfile
import unittest

from solve import foot_plan, read_loom, run
from treadle import compile_to
from verify import compare
from wif import Draft, mask, read_draft


HERE = Path(__file__).resolve().parents[1]
EX = HERE/'examples'
def loom(t, pairs='all'):
    return read_loom(dict(mechanism='rising_union',treadles=t,allowed_pairs=pairs))


def brute_score(shafts, size, pairs, picks):
    """All column assignments, all legal postures *and* single/double foot choices."""
    places = tuple(combinations(range(1,size+1),2))
    best = None
    for board in product(range(2**shafts), repeat=size):
        curve = {(1,size):(0,0)}
        for shed in picks:
            updated = {}
            for l,r in places:
                actions = [(0,0),(1,0),(0,1)] + ([(1,1)] if (l,r) in pairs else [])
                for a,b in actions:
                    if (board[l-1]*a | board[r-1]*b) != shed:
                        continue
                    for (x,y),(d,m) in curve.items():
                        score = (d+a*b, m+abs(l-x)+abs(r-y))
                        if (l,r) not in updated or updated[l,r]>score:
                            updated[l,r]=score
            curve=updated
            if not curve:
                break
        if curve:
            value=min(curve.values())
            if best is None or best>value:
                best=value
    return best


class Compiler(unittest.TestCase):
    def test_independent_four_shaft_oracle(self):
        for size,pairs,sequence in [(2,[[1,2]],(5,10,15,10,5,15)),(2,[[1,2]],(1,2,4)),
                  (3,[[1,2],[2,3]],(8,2,10,4,6,8,2)),(3,[[1,3]],(1,2,4,3,6))]:
            profile=loom(size,pairs)
            expected=brute_score(4,size,profile.pairs,sequence)
            status, best, info=run(Draft(4,(1,2,3,4),sequence),profile,100000)
            self.assertEqual((status,best and best[0]),('infeasible',None) if expected is None else ('optimal',expected))

    def test_span_counterexample(self):
        # Each singleton and each pair must have a distinct action.
        draft=Draft(3,(1,2,3),(1,2,4,3,5,6))
        self.assertEqual(run(draft,loom(3),4096)[0],'optimal')
        self.assertEqual(run(draft,loom(3,[[1,2],[2,3]]),4096)[0],'infeasible')

    def test_budget_status(self):
        status,best,stats=run(Draft(3,(1,2,3),(1,2,4)),loom(2),0)
        self.assertEqual((status,best,stats['exact_boards']),('unknown',None,0))
        status,best,stats=run(read_draft(EX/'tim14.wif'),loom(10),0)
        self.assertEqual((status,best[0][0]),('feasible',5))

    def test_public_table_both_transcriptions(self):
        ref=json.loads((EX/'tim.reference.json').read_text())
        target=[mask(original) for original in ref['original']]
        self.assertEqual(target,list(read_draft(EX/'tim14.wif').picks))
        for i,pressed in enumerate(ref['translation']):
            lifts=set().union(*(ref['reduced'][j-1] for j in pressed))
            self.assertEqual(mask(lifts),target[i])

    def test_compile_replay_foot_score_and_wif(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'compiled'
            report=compile_to(EX/'tim14.wif',EX/'ten.json',out,40)
            board=list(csv.DictReader((out/'tieup.csv').read_text().splitlines()))
            steps=list(csv.DictReader((out/'score.csv').read_text().splitlines()))
            moves=doubles=0
            previous=1,10
            for score,lift in zip(steps,read_draft(EX/'tim14.wif').picks,strict=True):
                pos=tuple(int(score[foot+'_position']) for foot in ('left','right'))
                self.assertLess(*pos)
                moves+=sum(abs(i-j) for i,j in zip(previous,pos))
                previous=pos
                active=[p for p,f in zip(pos,('left','right')) if score[f+'_press']=='1']
                doubles+=len(active)==2
                generated={int(x) for j in active for x in board[j-1]['tie_to_shafts'].split(',') if x!='0'}
                self.assertEqual(lift,mask(generated))
            self.assertEqual(report['cost'],{'foot_travel':moves,'double_picks':doubles})
            self.assertEqual(compare(EX/'tim14.wif',out/'woven.wif')['cells'],224)
            changed=(out/'woven.wif').read_text().replace('[TREADLING]\n1=1\n','[TREADLING]\n1=2\n')
            if changed==(out/'woven.wif').read_text(): # reducer may reorder labels
                import re
                changed=re.sub(r'(\[TREADLING\]\n1=)[^\n]+',r'\g<1>0',(out/'woven.wif').read_text())
            (out/'woven.wif').write_text(changed)
            with self.assertRaisesRegex(ValueError,'pick 1'):
                compare(EX/'tim14.wif',out/'woven.wif')
            with self.assertRaisesRegex(ValueError,'already exists'):
                compile_to(EX/'tim14.wif',EX/'ten.json',out,40)

    def test_different_threading_requires_different_drawdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            a=d/'changed.wif'
            a.write_text((EX/'sampler.wif').read_text().replace('[THREADING]\n1=1','[THREADING]\n1=2'))
            one=compile_to(EX/'sampler.wif',EX/'two.json',d/'one',512)
            two=compile_to(a,EX/'two.json',d/'two',512)
            self.assertNotEqual(one['verification']['drawdown_sha256'],two['verification']['drawdown_sha256'])
            with self.assertRaisesRegex(ValueError,'threading'):
                compare(a,d/'one'/'woven.wif')

    def test_private_text_and_core_errors(self):
        import configparser
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            path = p/'private.wif'
            base = (EX/'sampler.wif').read_text()
            note = '[Private LOOM NOTES]\ncheck loose tie cords\nmetadata=old\nmetadata=new\n'
            for i, source in enumerate([base + '\n' + note, base.replace('[LIFTPLAN]', note + '[LIFTPLAN]')]):
                path.write_text(source)
                out = p/f'out{i}'
                self.assertEqual(compile_to(path, EX/'two.json', out, 256)['status'], 'optimal')
                self.assertEqual(compare(path, out/'woven.wif')['cells'], 48)
            path.write_text(source.replace('[LIFTPLAN]', '[LIFTPLAN]\nunexpected bare text'))
            with self.assertRaises(configparser.ParsingError):
                read_draft(path)
            with self.assertRaises(ValueError):
                compare(path, out/'woven.wif')

    def test_inputs(self):
        for pair in ([[2,1]],[[1,4]],[[1,True]]):
            with self.assertRaises(ValueError):
                loom(3,pair)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'unusable.wif'
            for before,after in [('Rising Shed=true','Rising Shed=false'),('Rising Shed=true',''),
                                 ('[LIFTPLAN]\n1=1,3','[LIFTPLAN]\n1=5'),('Threads=8','Threads=12')]:
                path.write_text((EX/'sampler.wif').read_text().replace(before,after))
                with self.assertRaises(ValueError):
                    read_draft(path)

    def test_single_pedal_and_rest(self):
        status,best,stats=run(Draft(1,(1,),(1,0,1)),loom(1),8)
        self.assertEqual(status,'optimal')
        self.assertEqual(best[0],(0,0))
        self.assertEqual(best[2][1],(1,0,()))


if __name__=='__main__':
    unittest.main()
