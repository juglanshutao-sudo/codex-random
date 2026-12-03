import copy
import json
import random
import unittest
from game import Match, WORDS, safe_options
from play import demo
from replay import verify_record


class Rules(unittest.TestCase):
    def test_private_commitment(self):
        for proof, loser, reason in [('ghost',1,'proof'),('',0,'unsupported'),('GLOCKEN',0,'unsupported'),('APPLE',0,'unsupported')]:
            m=Match('duo')
            m.play('letter','g',proof)
            self.assertNotIn('proof', m.view()['rounds'][0]['moves'][0])
            m.play('challenge')
            self.assertEqual((m.current['result']['reason'],m.current['result']['loser']), (reason,loser))
            self.assertEqual(m.current['result']['proof'],proof.upper())
            self.assertEqual(m.turn,loser)

    def test_game_affixes_and_terminal(self):
        m=Match('duo')
        for c in 'GAME':
            m.play('letter',c,'GAMER')
        self.assertEqual(m.current['result']['reason'],'terminal')
        self.assertEqual(m.score,[0,1])
        with self.assertRaises(ValueError): m.play('challenge')

    def test_bluff_even_for_dead_fragment(self):
        m=Match('duo')
        for c in 'ZZZZZ': m.play('letter',c)
        self.assertIsNone(m.current['result'])
        m.play('challenge')
        self.assertEqual(m.score,[1,0])

    def test_validation_atomic(self):
        m=Match()
        for args in [('challenge',),('letter','ß'),('letter','AB'),('letter','A','!'),('next',)]:
            before=json.dumps(m.view())
            with self.assertRaises(ValueError): m.play(*args)
            self.assertEqual(json.dumps(m.view()),before)

    def test_finished_transcript_replays(self):
        old=demo()
        m=Match('duo')
        for idx,rnd in enumerate(old.view()['rounds']):
            if idx: m.play('next')
            for move in rnd['moves']:
                self.assertEqual(m.turn, move['player'])
                m.play('letter',move['prefix'][-1],move['proof'])
                self.assertEqual(m.prefix, move['prefix'])
            if 'challenger' in rnd['result']: m.play('challenge')
            self.assertEqual(m.current['result'],rnd['result'])
        self.assertEqual(m.view(),old.view())
        self.assertEqual(m.score,[5,3])
        with self.assertRaises(ValueError):m.play('next')

    def test_bot_ignores_hidden_evidence(self):
        for seed in range(60):
            choices=[]
            for witness in ['GHOST','']:
                m=Match('solo', random.Random(seed));m.play('letter','g',witness);m.computer()
                choices.append('challenge' if m.current['result'] else m.prefix)
            self.assertEqual(*choices)

    def test_complete_solo_matches(self):
        actions=set()
        for seed in range(25):
            rng=random.Random(seed)
            m=Match('solo',random.Random(seed))
            while not m.finished:
                if m.current['result']: m.play('next')
                elif m.turn==1:
                    before=len(m.current['moves']); m.computer()
                    if len(m.current['moves'])==before: actions.add('challenge')
                    elif not m.current['moves'][-1]['proof']:actions.add('bluff')
                    else:actions.add('extend')
                elif m.prefix and (rng.random()<0.5 or not safe_options(m.prefix)):
                    m.play('challenge')
                else:m.play('letter',rng.choice(safe_options(m.prefix)))
            self.assertIn(max(m.score),[5])
            self.assertLessEqual(len(m.rounds),9)
        self.assertEqual(actions,{'challenge','extend','bluff'})

    def test_archived_records_replay_before_opening(self):
        record = demo().view()
        self.assertEqual(verify_record(record), record)
        for key, replacement in [('score',[0,5]),('finished',False),('names',['A','B']),
                                 ('rounds',[]),('turn',False),('mode','unknown')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_record({**record,key:replacement})
        for path, value in [(('result','challenger'),0), (('result','proof'),'GLOOM'),
                            (('moves',0,'prefix'),'X'), (('moves',0,'proof'),'GADGET')]:
            altered = copy.deepcopy(record)
            node = altered['rounds'][0]
            for key in path[:-1]: node = node[key]
            node[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                verify_record(altered)

    def test_house_words(self):
        self.assertEqual(len(WORDS),2854)
        self.assertTrue(all(w.isascii() and w.isalpha() and 4<=len(w)<=9 for w in WORDS))


if __name__=='__main__':
    unittest.main(verbosity=2)
