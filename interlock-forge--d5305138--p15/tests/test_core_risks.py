"""Recovery V0: execute before restoring production modules."""
import unittest
from interlock_forge.model import make_recipe
from interlock_forge.solver import solve
from interlock_forge.validator import validate_trace
from interlock_forge.mesh import piece_mesh, audit_mesh

class CoreRisks(unittest.TestCase):
    def test_zero_budget_is_unknown(self):
        r=make_recipe({'A':[(0,0,0)],'B':[(1,0,0)]})
        self.assertEqual(solve(r,max_nodes=0)['status'],'unknown')

    def test_endpoint_clear_tunnel_rejected(self):
        r=make_recipe({'A':[(0,0,0)],'B':[(1,0,0)]})
        t={'recipe_hash':r['fingerprint'],'moves':[
            {'kind':'remove','pieces':['A'],'axis':'x','distance':3},
            {'kind':'remove','pieces':['B'],'axis':'y','distance':3}]}
        v=validate_trace(r,t)
        self.assertFalse(v['valid'])
        self.assertIn('collision',' '.join(v['errors']))

    def test_adjacent_voxels_stay_one_closed_solid(self):
        a=audit_mesh(*piece_mesh([(0,0,0),(1,0,0)],10,.2))
        self.assertTrue(a['watertight'],a)
        self.assertEqual(a['surface_components'],1)
        self.assertAlmostEqual(a['volume_mm3'],19.6*9.6*9.6,places=5)
        self.assertEqual(a['bounds_mm'],[[.2,.2,.2],[19.8,9.8,9.8]])

if __name__=='__main__':unittest.main()
