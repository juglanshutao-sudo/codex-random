import json
from itertools import product
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from peg import Grammar, GrammarError, evaluate
from witness import compare

ROOT = Path(__file__).resolve().parent
OLD, NEW = (ROOT / 'examples' / f'query.{rev}.peg' for rev in ('old', 'new'))


def parse(source, text, visible=None):
    grammar = Grammar(source)
    return evaluate(grammar, text, grammar.rules if visible is None else visible)


class Semantics(unittest.TestCase):
    def test_choice_commits_and_whole_input_is_required(self):
        grammar = 'S <- ("a" / "ab") "c"'
        self.assertEqual(parse(grammar, 'abc')['state'], 'failed')
        self.assertEqual(parse('S <- "a" / "ab"', 'ab')['consumed'], [0, 1])
        self.assertTrue(parse('S <- ("a" "c") / "ab"', 'ab')['accepted'])

    def test_greedy_without_backtracking(self):
        for grammar in ('S <- "a"* "a"', 'S <- "a"? "a"', 'S <- "a"+ "a"'):
            self.assertFalse(parse(grammar, 'a')['accepted'])

    def test_predicate_discards_captures_and_hidden_parent_promotes(self):
        grammar = 'S <- &Wrap Wrap !.\nWrap <- A\nA <- "é"'
        self.assertEqual(parse(grammar, 'é', {'A'})['tree'],
                         [{'name': 'A', 'span': [0,1], 'children': []}])
        self.assertEqual(parse('S <- !A .\nA <- "é"', 'é')['state'], 'failed')

    def test_distinguishes_zero_width_from_failure(self):
        result = parse('S <- Z\nZ <- ""', '')
        self.assertTrue(result['accepted'])
        self.assertEqual(result['tree'][0]['children'][0]['span'], [0,0])
        self.assertEqual(parse('S <- ""', 'x')['state'], 'prefix')

    def test_marker_in_literal_and_unicode_offsets(self):
        grammar = 'S <- "#" "🌿" "\\n" # next\n'
        self.assertEqual(parse(grammar, '#🌿\n')['consumed'], [0,3])

    def test_progressing_recursion(self):
        result = parse('S <- "(" S ")" / ""', '((()))')
        self.assertTrue(result['accepted'])
        self.assertEqual(result['tree'][0]['children'][0]['span'], [1,5])

    def test_rejects_cycles_even_behind_nullable_prefix(self):
        for source in ('S <- S / "x"', 'S <- &A "x"\nA <- S', 'S <- X? A\nA <- S\nX <- "x"'):
            with self.subTest(source=source), self.assertRaisesRegex(GrammarError, 'left recursion'):
                Grammar(source)

    def test_rejects_zero_progress_even_when_indirect(self):
        for source in ('S <- (&"a")*','S <- (A / "x")+\nA <- B?\nB <- "b"','S <- ""*'):
            with self.subTest(source=source), self.assertRaisesRegex(GrammarError, 'zero-progress'):
                Grammar(source)

    def test_invalid_grammar(self):
        for source in ('','S <- Q','S <- "a"\nS <- "b"','S <- "a" /',
                       'S <- ("a"', 'S <- "x"**','S <- "a"^','S <- "\\uD800"'):
            with self.subTest(source=source), self.assertRaises(GrammarError):
                Grammar(source)


class Search(unittest.TestCase):
    def setUp(self):
        self.pair = [Grammar(p.read_text()) for p in (OLD, NEW)]
        self.public = {'Query','Less','Equal','Bare','Name'}

    def test_independent_query_oracle(self):
        # Enumerate with an independent regular-language description and explicit
        # bare-identifier tree prediction. Check ALL categories and first ranks.
        import re
        counts, first = dict.fromkeys(('added','removed','tree'),0), {}
        rank = 0
        for length in range(6):
            for pieces in product('<=ab', repeat=length):
                rank += 1
                text = ''.join(pieces)
                kind = next((k for k, pattern in [('added','[ab]+=[ab]+'),
                                                  ('removed','[ab]+<[ab]+'),
                                                  ('tree','[ab]+')]
                             if re.fullmatch(pattern,text)), None)
                if kind:
                    counts[kind] += 1
                    first.setdefault(kind,(text,rank))
        report = compare(self.pair, self.public, 'ba=<', 5, 100000)
        self.assertEqual(report['differences'], counts)
        for kind, w in report['witnesses'].items():
            self.assertEqual((w['input'], w['rank']),first[kind])
            self.assertEqual(w['all_shorter_checked'],sum(4**i for i in range(w['length'])))
            self.assertEqual(w['rank'], 1+w['all_shorter_checked']+w['earlier_same_length_checked'])
        self.assertEqual(report['checked'],rank)

    def test_projection_hides_tree_change(self):
        for public in ({'Query','Name'},set()):
            report = compare(self.pair, public, 'ab', 3, 100)
            self.assertEqual(report['differences'], {'added':0,'removed':0,'tree':0})

    def test_changed_span_and_changed_nesting(self):
        old = Grammar('S <- A "a"\nA <- "a"')
        new = Grammar('S <- A\nA <- "aa"')
        report = compare([old,new],{'A'},'a',2,10)
        self.assertEqual(report['witnesses']['tree']['input'],'aa')
        nested = [Grammar('S <- A\nA <- B\nB <- "x"'),
                  Grammar('S <- B\nB <- A\nA <- "x"')]
        report = compare(nested,{'A','B'},'x',1,10)
        self.assertEqual(report['witnesses']['tree']['input'],'x')

    def test_first_witness_in_partial_length_and_exact_budget(self):
        report = compare(self.pair,self.public,'<=ab',5,4)
        self.assertEqual((report['stop'],report['checked'],report['complete_through']),('budget',4,0))
        self.assertEqual(report['witnesses']['tree']['input'],'a')
        self.assertEqual(compare(self.pair,self.public,'ab',2,7)['stop'],'complete')

    def test_cancelled_after_three_and_zero_time(self):
        checks = iter([False,False,False,True])
        report = compare(self.pair,self.public,'ab',5,100,cancelled=lambda:next(checks))
        self.assertEqual((report['checked'],report['complete_through'],report['stop']),(3,1,'cancelled'))
        report = compare(self.pair,self.public,'ab',5,100,seconds=0)
        self.assertEqual((report['checked'],report['complete_through'],report['stop']),(0,-1,'time'))

    def test_resource_cutoff_is_an_incomplete_candidate(self):
        rules = ['A0 <- ""'] + [f'A{i} <- A{i-1} A{i-1}' for i in range(1,14)]
        giant = Grammar('\n'.join(reversed(rules)))
        report = compare([giant,giant],set(giant.rules),'ab',1,3)
        self.assertEqual((report['stop'],report['checked'],report['complete_through']),('resource',0,-1))

    def test_bounds_and_bad_alphabet(self):
        for a, n, b, t in [('',0,1,None),('aa',0,1,None),('a',65,1,None),
                            ('a',1,0,None),('a',0,1,float('nan'))]:
            with self.assertRaises(ValueError):
                compare(self.pair,self.public,a,n,b,t)


class Commands(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable,'-B',str(ROOT/'witness.py'),*map(str,args)],
                              capture_output=True, text=True)

    def test_end_to_end_suite_and_detect_regression(self):
        with TemporaryDirectory() as d:
            suite, report = Path(d)/'suite.json', Path(d)/'report.json'
            r = self.cli('compare',OLD,NEW,'--alphabet','ab<=','--max-length',4,
                         '--json',report,'--cases',suite)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(json.loads(report.read_text())['checked'],341)
            self.assertEqual(self.cli('replay',OLD,NEW,suite).returncode,0)
            # Introduce a mistake while preserving the names in the old contract.
            altered = Path(d)/'altered.peg'
            altered.write_text(NEW.read_text().replace(' / "="',' / "@"'))
            r = self.cli('replay',OLD,altered,suite)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertIn("FAIL new 'a=a'",r.stdout)

    def test_cli_inspect_limits_and_paths(self):
        result = self.cli('inspect',OLD,NEW,'a<a','--public','Query,Less')
        self.assertIn('new: prefix', result.stdout)
        self.assertIn('committed arm',result.stdout)
        self.assertEqual(self.cli('compare',OLD,NEW,'--alphabet','a','--max-length','1',
                                  '--json',OLD).returncode,2)
        self.assertEqual(self.cli('compare',OLD,NEW,'--alphabet','a','--max-length','1',
                                  '--budget','1').returncode,3)
        self.assertEqual(self.cli('inspect',OLD,NEW,'a','--public','Typo').returncode,2)


if __name__ == '__main__':
    unittest.main()
