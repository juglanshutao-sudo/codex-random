"""Conservation tests use global invariants and a known translation, not flux mirrors."""
import tempfile, unittest
from pathlib import Path
import numpy as np
from tidal.core import Fluid,Config
from tidal.score import make_score
from tidal.transport import fine_faces,advect_fct

class ConservativeTransport(unittest.TestCase):
    def flow(self):
        s=Fluid(Config(nx=48,ny=27,dye_scale=2),make_score())
        rng=np.random.default_rng(921)
        s.u[:]=rng.normal(0,.05,s.u.shape);s.v[:]=rng.normal(0,.05,s.v.shape)
        s.project(.02)
        return s

    def test_zero_flow_exact_identity(self):
        sim=self.flow();sim.u[:]=0;sim.v[:]=0
        q=np.random.default_rng(49).uniform(size=sim.dye_fluid.shape);q[~sim.dye_fluid]=0
        u,v=fine_faces(sim)
        actual,stats=advect_fct(q,u,v,sim.dye_fluid,sim.h/2,.2,.8)
        self.assertTrue(np.array_equal(q,actual))
        self.assertEqual(stats['subcycles'],1)

    def test_baffle_mass_bounds_and_fine_divergence(self):
        sim=self.flow();u,v=fine_faces(sim);h=sim.h/2
        div=(np.diff(u,axis=1)+np.diff(v,axis=0))/h
        self.assertLess(float(abs(div[sim.dye_fluid]).max()),1e-10)
        q=np.random.default_rng(75).uniform(size=sim.dye_fluid.shape);q[~sim.dye_fluid]=0
        original=float(q.sum());peak=float(q.max())
        for _ in range(12):q,stats=advect_fct(q,u,v,sim.dye_fluid,h,.3,.8)
        self.assertLess(abs(float(q.sum())-original)/original,1e-12)
        self.assertGreaterEqual(float(q.min()),-1e-12)
        self.assertLessEqual(float(q.max()),peak+1e-10)
        self.assertEqual(float(abs(q[~sim.dye_fluid]).max()),0)
        self.assertGreater(stats['subcycles'],1)
        self.assertLessEqual(stats['outgoing_cfl'],.8+1e-12)

    def test_constant_scalar_preserved_on_incompressible_grid(self):
        sim=self.flow();u,v=fine_faces(sim)
        q=sim.dye_fluid.astype(float)*.7
        actual,_=advect_fct(q,u,v,sim.dye_fluid,sim.h/2,.1,.8)
        self.assertLess(float(abs(actual-q).max()),1e-12)

    def test_fct_checkpoint_exact_continuation(self):
        cfg=Config(nx=48,ny=27,dye_scale=2,dye_dtype='float64',scalar_velocity='rt0',dye_scheme='fct-mc-ssp2')
        sim=Fluid(cfg,make_score())
        for _ in range(18):sim.step()
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'state.npz';sim.save(out);copy=Fluid.load(out)
            for _ in range(12):sim.step();copy.step()
            self.assertEqual(sim.state_hash(),copy.state_hash())


class PairState(unittest.TestCase):
    def test_pair_ledger_and_geometry_are_bound_and_replay_is_exact(self):
        import json
        from tidal.comparison import Pair
        study=json.loads(Path('recipes/transport-study-v3.json').read_text())
        study.update(nx=48,ny=27,dye_scale=2)
        a=Pair(study,make_score())
        for _ in range(12):a.step()
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'pair.npz';a.save(path);b=Pair.load(path)
            with np.load(path,allow_pickle=False) as z:data={k:z[k].copy() for k in z.files}
            m=json.loads(str(data['metadata']));m['ledger']['fct-mc-ssp2']['expected'][0]+=.1
            data['metadata']=np.array(json.dumps(m));np.savez_compressed(path,**data)
            with self.assertRaisesRegex(ValueError,'checksum'):Pair.load(path)
            for _ in range(6):a.step();b.step()
            self.assertEqual(a.physical_hash(),b.physical_hash())
            self.assertEqual(a.flow_chain,b.flow_chain)
            for method in a.ledger:
                for key in ('expected','deposited','decay_sink','geometry_sink','saturation_sink','advection_defect_sum','max_abs_residual'):
                    self.assertEqual(a.ledger[method][key],b.ledger[method][key])

if __name__=='__main__':unittest.main()
