import random
import sqlite3
import unittest

import folio


class Premise(unittest.TestCase):
    def test_branching_code_point_and_origin_oracle(self):
        seed = 13991
        rng = random.Random(seed)
        alphabet = "a檔🌉e\u0301\u200d🚊\r\n\x00"
        db = sqlite3.connect(":memory:")
        db.row_factory = sqlite3.Row
        self.addCleanup(db.close)
        folio.initialize(db, alphabet)
        heads = {"main": 1}
        oracle = {1: [(c, 1, i) for i, c in enumerate(alphabet)]}
        for _ in range(200):
            if rng.random() < .15:
                name = f"leaf{len(heads)}"
                head = rng.choice(list(oracle))
                folio.branch(db, name, f"r{head}")
                heads[name] = head
            name = rng.choice(list(heads))
            old = oracle[heads[name]]
            start, end = sorted(rng.choices(range(len(old)+1), k=2))
            if rng.random() < .45:
                donor = rng.choice(list(oracle))
                a, b = sorted(rng.choices(range(len(oracle[donor])+1), k=2))
                new = folio.splice(db, name, start, end, donor=(f"r{donor}", a, b))
                replacement = oracle[donor][a:b]
            else:
                text = "".join(rng.choices(alphabet, k=rng.randrange(9)))
                new = folio.splice(db, name, start, end, text=text)
                replacement = [(c, new, i) for i, c in enumerate(text)]
            heads[name] = new
            oracle[new] = old[:start] + replacement + old[end:]
        for rev, expected in oracle.items():
            actual = []
            for logical, p in folio.spans(db, rev, 0, len(expected)):
                self.assertEqual(logical, len(actual))
                actual.extend((c,p.origin,p.source+i) for i,c in enumerate(folio.fragment(db,p)))
            self.assertEqual(actual, expected, f"r{rev}, seed {seed}")
            for i, (char, origin, source) in enumerate(expected):
                [(offset, piece)] = folio.spans(db, rev, i, i+1)
                self.assertEqual((offset, folio.fragment(db,piece), piece.origin, piece.source),
                                 (i, char, origin, source))
        self.assertEqual(dict(db.execute("SELECT name,head FROM branches")), heads)
        print(f"seed={seed} revisions={len(oracle)} branches={len(heads)} "
              f"verified_character_origins={sum(map(len,oracle.values()))}")
