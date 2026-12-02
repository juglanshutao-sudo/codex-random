import unittest
from effort import select_policy

def row(design,map_id,route,errors):
    return dict(design=design,plots=4,map_id=map_id,route=route,
                observed_ae=errors[0],jack1_ae=errors[1],chao2_ae=errors[2])

class ProspectiveBudget(unittest.TestCase):
    def test_fit_cannot_see_held_errors(self):
        data=[row("nearest",0,1,[4,3,2]),row("nearest",1,2,[0,1,9]),
              row("stratified",0,10,[0,1,2]),row("stratified",1,8,[8,0,1])]
        limited=select_policy(data,5,1,"all")
        self.assertEqual((limited["policy"],limited["estimator"],limited["held_mae"]),
                         ("nearest","chao2",9))
        self.assertEqual(limited["held_over_budget"],1)
        free=select_policy(data,5,0,"all")
        self.assertEqual((free["policy"],free["estimator"],free["held_mae"]),
                         ("stratified","observed",8))
        self.assertEqual(select_policy(data,3,0,"all")["policy"],"none")
