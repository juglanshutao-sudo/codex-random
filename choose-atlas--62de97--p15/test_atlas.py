import concurrent.futures
import itertools
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from atlas import advance, connect, init, rank, shard, state, step, total, unrank


class Atlas(unittest.TestCase):
    def test_entire_small_universe(self):
        for n in range(12):
            for k in range(n+1):
                rows=list(itertools.combinations(range(n),k))
                self.assertEqual(total(n,k),len(rows))
                for i, row in enumerate(rows):
                    self.assertEqual(tuple(unrank(n,k,i)),row)
                    self.assertEqual(rank(n,k,row),i)
                    if i+1<len(rows):
                        items=list(row)
                        advance(n,items)
                        self.assertEqual(tuple(items),rows[i+1])

    def test_large(self):
        n,k=10**9,22
        size=total(n,k)
        for i in (0,1,size//2,size-2,size-1):
            self.assertEqual(rank(n,k,unrank(n,k,i)),i)

    def test_shards(self):
        for total_size in range(26):
            for parts in (1,2,7,30):
                slices=[range(*shard(total_size,parts,i)) for i in range(parts)]
                self.assertEqual([x for s in slices for x in s],list(range(total_size)))
                self.assertLessEqual(max(map(len,slices))-min(map(len,slices)),1)

    def test_bad_input(self):
        cases=[(unrank,(0,0,1)),(rank,(3,2,[1,1])),(rank,(3,2,[-1,1])),
               (unrank,(7,8,0)),(shard,(9,0,0)),(rank,(3,2,[0]))]
        for f,args in cases:
            with self.assertRaises(ValueError):
                f(*args)

    def test_resume_concurrent_and_abort(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"job.sqlite"
            init(dest,8,3,2,1)
            with self.assertRaises(FileExistsError):
                init(dest,0,0,1,0)
            db=connect(dest)
            self.assertEqual(step(db,3)["next"],"31")
            db.execute("""CREATE TRIGGER stop_batch BEFORE INSERT ON output WHEN NEW.rank='33'
                       BEGIN SELECT RAISE(ABORT, 'injected write failure'); END""")
            with self.assertRaises(sqlite3.IntegrityError):
                step(db,5)
            self.assertEqual(state(db)[-1],31)
            self.assertEqual(db.execute("SELECT count(*) FROM output").fetchone(),(3,))
            db.execute("DROP TRIGGER stop_batch")
            db.close()
            def worker():
                connection=connect(dest)
                try:
                    return step(connection,7)
                finally:
                    connection.close()
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                states=list(pool.map(lambda _:worker(), range(4)))
            self.assertTrue(any(s["complete"] for s in states))
            db=connect(dest,readonly=True)
            rows=[(int(i),tuple(json.loads(x))) for i,x in db.execute("SELECT rank,items FROM output ORDER BY seq")]
            self.assertEqual(rows,list(enumerate(itertools.combinations(range(8),3)))[28:])
            db.close()

if __name__=="__main__":
    unittest.main()
