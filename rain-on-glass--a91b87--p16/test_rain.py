import unittest
import numpy as np
from rain import COUNT, CUTS, SEED, Drop, Pane, merge


class RainTests(unittest.TestCase):
    def test_collision_preserves_mass_position_and_momentum(self):
        a=Drop(10,17,2,5,True)
        b=Drop(4,8,4,.5)
        p=merge(a,b)
        self.assertEqual((p.mass,p.x,p.y,p.speed,p.mobile),(6,6,11,2,True))
        self.assertAlmostEqual(p.radius**3,a.radius**3+b.radius**3)

    def test_actual_overlaps_and_bin_edge(self):
        p=Pane(1)
        p.drops=[Drop(31,41,2),Drop(34,41,2),Drop(37,41,2),Drop(122,41,2)]
        p.coalesce()
        self.assertEqual(p.joins,2)
        self.assertEqual([d.mass for d in p.drops],[6,2])

    def test_pinning_and_trail(self):
        p=Pane(2)
        a,b=Drop(100,100,.5),Drop(140,100,10)
        p.move(a); p.move(b)
        self.assertEqual(a.y,100)
        self.assertGreater(b.y,100)
        self.assertGreater(p.film.sum(),0)
        self.assertAlmostEqual(p.film.sum()+b.mass,10)
        b.mass=.1
        p.move(b)
        self.assertFalse(b.mobile)

    def test_different_seeds_replay_and_balance_every_tick(self):
        traces=[]
        for seed in (SEED,SEED,8,-17):
            p=Pane(seed); rows=[]
            for frame in range(COUNT):
                p.step()
                row=p.ledger()
                self.assertLess(abs(row['error']),1e-8)
                self.assertTrue(np.all(p.film>=0))
                self.assertTrue(all(d.mass>0 for d in p.drops))
                rows.append(row)
            self.assertEqual(rows[CUTS[1]-1]['impacts'],rows[-1]['impacts'])
            self.assertGreater(rows[CUTS[1]-1]['impacts']-rows[CUTS[0]-1]['impacts'],
                               2*(rows[CUTS[0]-1]['impacts']))
            self.assertGreater(rows[-1]['merged'],0)
            self.assertGreater(rows[-1]['runoff'],0)
            traces.append((rows, p.film.tobytes(), repr(p.drops)))
        self.assertEqual(traces[0],traces[1])
        self.assertNotEqual(traces[1],traces[2])
        self.assertNotEqual(traces[2],traces[3])


if __name__=='__main__': unittest.main()
