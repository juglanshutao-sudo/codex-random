import json
import tempfile
from pathlib import Path
from unittest import TestCase, main
from engine import Book, HOUSE, Match, WORDS
from parlor import save, load, study

class Rules(TestCase):
    def test_terminal_priority_and_floor(self):
        g=Match(0,'duo')
        for c in 'car': g.input(c)
        self.assertEqual(g.phase,'play')
        g.input('t')
        self.assertEqual((g.phase,g.score),('interval',[1,0]))
        g.input('next')
        self.assertEqual(g.turn,1)

    def test_proof_success_and_failure(self):
        for word,score in [('badge',[1,0]),('elm',[0,1]),('yyzz',[0,1]),('halo',[0,1])]:
            g=Match(4,'duo')
            g.input('b')
            g.input('challenge')
            with self.assertRaises(ValueError): g.input('prove 123')
            self.assertEqual(g.phase,'proof')
            g.input('prove '+word)
            self.assertEqual(g.score,score)

    def test_empty_and_invalid(self):
        g=Match(0)
        for cmd in ('ab','α','challenge','prove jazz','?','1','next'):
            with self.assertRaises(ValueError): g.input(cmd)
        self.assertEqual((g.prefix,g.commands),('',[]))

    def test_bluff_only_resolves_after_challenge(self):
        g=Match(5,'duo')
        for c in 'xxx': g.input(c)
        self.assertEqual((g.prefix,g.phase),('xxx','play'))
        g.input('challenge')
        g.input('fold')
        self.assertEqual(g.score,[0,1])

    def test_limited_memory(self):
        g=Match(426)
        g.input('c')
        g.input('a')
        self.assertEqual((g.prefix,g.score),('clan',[1,0]))
        self.assertNotIn('clan',g.guest.memory.words)
        self.assertIn('clan',HOUSE.words)

    def test_complete_match_and_receipt(self):
        g=Match(426)
        for cmd in 'c a next challenge next x fold next challenge'.split():g.input(cmd)
        self.assertEqual((g.phase,g.score),('over',[1,3]))
        with self.assertRaises(ValueError):g.input('next')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'receipt.json'
            save(g,p)
            reread=load(p)
            self.assertEqual((g.events,g.phase,g.score),(reread.events,reread.phase,reread.score))
            doc=json.loads(p.read_text())
            for patch in [dict(edition='bad'),dict(commands=['next']),dict(commands=['a']*401),dict(seed=True),dict(seats=[])]:
                with self.assertRaises(ValueError):Match.restore(doc|patch)
            p.write_bytes(b' '*32769)
            with self.assertRaises(ValueError):load(p)

    def test_unfinished_proof_reload(self):
        g=Match(7)
        g.input('x')
        self.assertEqual(g.phase,'proof')
        self.assertEqual(Match.restore(g.record()).phase,'proof')

    def test_branch_value(self):
        book=Book(['clam','clamp','clash'])
        self.assertTrue(book.winning('cla'))
        self.assertFalse(book.winning('clas'))
        self.assertTrue(any('forces a win' in s for s in study('cla')))
        self.assertTrue(any('already closes' in s for s in study('clam')))

    def test_cap_and_alphabet(self):
        self.assertTrue(all(w.isascii() and w.isalpha() and w==w.lower() for w in WORDS))
        self.assertEqual(len(WORDS),len(set(WORDS)))
        g=Match(1,'duo')
        for _ in range(32):g.input('x')
        with self.assertRaises(ValueError):g.input('x')
        g.input('challenge')
        g.input('fold')
        self.assertEqual(g.phase,'interval')

    def test_receipt_comparison(self):
        from lesson import comparison
        g=load(Path(__file__).with_name('examples')/'evening.json')
        actual=comparison(g,'1 4')
        self.assertIn('PLAYED  +N   CLAN',actual)
        self.assertIn('  Ada: writer can force a win.',actual)
        self.assertIn('  House: writer loses immediately.',actual)
        self.assertIn('ALTERNATIVE  +S   CLAS',actual)
        self.assertIn('  Ada: no known word on this branch.',actual)
        self.assertIn('  House: writer can force a win.',actual)
        self.assertEqual(actual,comparison(g))
        self.assertEqual(actual,comparison(Match.restore(g.record()),'1'))

    def test_sealed_only_and_event_numbers(self):
        from lesson import comparison
        g=Match(426)
        g.input('c')
        with self.assertRaises(ValueError):comparison(g,'1 2')
        g.input('a')
        for invalid in ['0','-1','1 5','1 0','1 99','2','1 1 1','no']:
            with self.assertRaises(ValueError):comparison(g,invalid)
        g.input('next')
        self.assertIn('ROUND 01  /  MOVE 04  /  Ada',comparison(g,'1 4'))
        with self.assertRaises(ValueError):comparison(g,'2 1')

    def test_duo_bluff_and_unlisted_alternative(self):
        from lesson import comparison
        g=Match(11,'duo')
        for cmd in ['x','x','challenge','fold']:g.input(cmd)
        lines=comparison(g,'1 2')
        self.assertIn('No other listed continuation from this rack.',lines)
        self.assertIn('  House: no known word on this branch.',lines)
        self.assertFalse(any('Ada' in l for l in lines))


if __name__=='__main__':main(verbosity=2)
