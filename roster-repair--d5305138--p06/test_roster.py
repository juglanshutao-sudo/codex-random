import unittest
from roster import solve

def small():
    ids = ['d1','d2','d3']
    return dict(employees=[dict(id=n, skills=['desk'], available=ids.copy()) for n in 'AB'],
                slots=[dict(id=s, start=f'2026-12-0{i}T08:00', end=f'2026-12-0{i}T12:00', skill='desk') for i,s in enumerate(ids,1)],
                baseline=dict.fromkeys(ids,'A'), locked=[], rest_minutes=720, max_consecutive=3)

class Risk(unittest.TestCase):
    def test_precedence(self):
        self.assertEqual(solve(small())['objective'], [0,9])

    def test_unknown(self):
        self.assertEqual(solve(small(), nodes=0)['status'], 'unknown')

class Verification(unittest.TestCase):
    def test_oracle(self):
        from itertools import product
        from random import Random
        from verify import audit
        rng=Random(603)
        for case in range(90):
            p=small()
            p['max_consecutive']=rng.randint(1,3)
            for e in p['employees']:
                e['available']=[s for s in e['available'] if rng.random()<.8]
            p['locked']=['d2'] if case%4==0 else []
            p['baseline']={s:rng.choice('AB') for s in ['d1','d2','d3']}
            candidates=[]
            for picks in product('AB',repeat=3):
                errors,score=audit(p,dict(zip(['d1','d2','d3'],picks)))
                if not errors:
                    candidates.append(score)
            r=solve(p)
            self.assertEqual(r['objective'], min(candidates) if candidates else None)
            self.assertEqual(r['status'],'optimal' if candidates else 'infeasible')
            if candidates:
                self.assertEqual(audit(p,r['assignment']),([],min(candidates)))

    def test_overnight_minute(self):
        from verify import audit
        p=small()
        p['slots'][0]['end']='2026-12-02T00:00'
        p['rest_minutes']=480
        self.assertEqual(audit(p,p['baseline'])[0],[])
        self.assertEqual(solve(p)['objective'],[0,9])
        p['rest_minutes']=481
        self.assertTrue(audit(p,p['baseline'])[0])
        self.assertEqual(solve(p)['objective'],[1,5])

    def test_capacity_and_cutoff(self):
        from verify import audit
        p=small()
        for s in p['slots']:
            s.update(start='2026-12-01T08:00',end='2026-12-01T12:00')
        self.assertTrue(audit(p,p['baseline'])[0])
        self.assertEqual(solve(p)['status'],'infeasible')
        self.assertEqual(solve(small(),seconds=0)['status'],'unknown')
        r=solve(small(),nodes=4)
        self.assertEqual(r['status'],'unknown')
        self.assertEqual(audit(small(),r['assignment']),([],r['objective']))

    def test_lock_and_qualification(self):
        p=small()
        p['locked']=['d1']
        p['employees'][0]['skills']=[]
        r=solve(p)
        self.assertEqual(r['status'],'infeasible')
        self.assertEqual(r['dead_end']['exclusions'],{'A':'missing skill desk','B':'locked to A'})
