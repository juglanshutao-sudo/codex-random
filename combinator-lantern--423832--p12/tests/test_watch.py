"""Residual correspondence for one selected occurrence, including equal siblings."""
import subprocess
import sys
import unittest

from ski import parse, run
from lineage import Witness


class WatchTests(unittest.TestCase):
    def observe(self, source, origin, strategy='normal'):
        term = parse(source)
        witness = Witness(term, origin)
        states = [tuple(witness.paths)]
        def visit(n, path, rule, before, start, stop, after):
            witness.advance(path, rule)
            states.append(tuple(witness.paths))
        run(term,strategy,visit=visit)
        return states

    def test_duplicate_then_keep_one(self):
        self.assertEqual(self.observe('SKKx','R'), [('R',),('LR','RR'),('',)])

    def test_equal_spellings_are_different_occurrences(self):
        for origin, final in [('LLR','LL'),('LR','RL')]:
            self.assertEqual(self.observe('Sxxx',origin),[(origin,),(final,)])
        self.assertEqual(self.observe('Kxx','R'),[('R',),()])

    def test_context_and_rewrite_skeleton(self):
        self.assertEqual(self.observe('f(Iz)','root'),[('',),('',)])
        self.assertEqual(self.observe('f(Iz)','R'),[('R',),()])
        self.assertEqual(self.observe('f(Iz)','RR'),[('RR',),('R',)])
        self.assertEqual(self.observe('Kx(Iy)','RR','applicative'),
                         [('RR',),('R',),()])

    def test_invalid_location(self):
        for src, loc in [('Kx','LL'),('x','R'),('Kx','Z')]:
            with self.assertRaises(ValueError): Witness(parse(src),loc)

    def test_frozen_proof_replay_tracks_origins(self):
        out=subprocess.run([sys.executable,'-B','lantern.py','check','examples/discard.json',
                            '--replay','--watch','RR'],capture_output=True,text=True)
        self.assertEqual(out.returncode,0,out.stderr)
        self.assertIn('RLR, RRR',out.stdout)

    def test_same_unlabelled_term_different_origins(self):
        states = self.observe('Ka(SII(SII))','RR','applicative')
        self.assertEqual(states,[('RR',), ('RLR','RRR'), ('RL','RRR'), ('RL','RR')])

    def test_against_tagged_tree_oracle(self):
        # Tag every node by its initial address. Contract by constructing
        # annotated application trees; only reused subtrees retain their tags.
        import random
        rng = random.Random(378)
        def generate(leaves):
            if leaves == 1:
                return rng.choice('SKIxy')
            split = rng.randrange(1,leaves)
            return '.' + generate(split) + generate(leaves-split)
        def read(chars, addr):
            ch = next(chars)
            if ch == '.':
                return addr, read(chars,addr+'L'), read(chars,addr+'R')
            return addr, ch
        def contract(t,path,rule):
            if path:
                tag, left, right = t
                if path[0]=='L':
                    return tag,contract(left,path[1:],rule),right
                return tag,left,contract(right,path[1:],rule)
            if rule=='I':
                return t[2]
            if rule=='K':
                return t[1][2]
            x,y,z=t[1][1][2],t[1][2],t[2]
            return None,(None,x,z),(None,y,z)
        def collect(t, path, by_tag):
            by_tag.setdefault(t[0],[]).append(path)
            if len(t)==3:
                collect(t[1],path+'L',by_tag)
                collect(t[2],path+'R',by_tag)
        inspected = 0
        for _ in range(150):
            code = generate(rng.randrange(2,16))
            for strategy in ('normal','applicative'):
                tagged = read(iter(code),'')
                origins = {}
                collect(tagged,'',origins)
                tracks = {p:Witness(code,p) for p in origins}
                for path, rule in run(code,strategy,12,85)['moves']:
                    tagged = contract(tagged,path,rule)
                    observed = {}
                    collect(tagged,'',observed)
                    for origin, witness in tracks.items():
                        witness.advance(path,rule)
                        self.assertEqual(witness.paths,sorted(observed.get(origin,[])))
                        inspected+=1
        self.assertGreater(inspected,1000)
