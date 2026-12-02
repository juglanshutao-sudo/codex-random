"""Public integrity contract derived from independent finding P16-CR-001."""
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from tidal.core import Fluid, Config
from tidal.score import make_score

ROOT=Path(__file__).resolve().parents[1]


def altered(source,target,edit):
    with np.load(source,allow_pickle=False) as z:
        data={key:z[key].copy() for key in z.files}
    metadata=json.loads(str(data['metadata']))
    edit(metadata)
    data['metadata']=np.array(json.dumps(metadata,ensure_ascii=False))
    np.savez_compressed(target,**data)


class CheckpointIntegrity(unittest.TestCase):
    def test_original_review_trigger_is_rejected(self):
        original=ROOT/'outputs/master/checkpoints/frame-0864.npz'
        with tempfile.TemporaryDirectory() as td:
            corrupt=Path(td)/'changed-gap.npz'
            altered(original,corrupt,lambda m:m.update(gap=0.0))
            with self.assertRaisesRegex(ValueError,'aperture|geometry'):
                Fluid.load(corrupt)

    def test_boundary_inconsistent_state_cannot_be_saved(self):
        sim=Fluid(Config(nx=48,ny=27,dye_scale=1),make_score())
        sim.u[0,0]=.1
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'bad.npz'
            with self.assertRaisesRegex(ValueError,'boundary|closed'):
                sim.save(out)
            self.assertFalse(out.exists())

    def test_geometry_changes_state_identity(self):
        sim=Fluid(Config(nx=48,ny=27,dye_scale=1),make_score())
        before=sim.state_hash()
        sim.set_geometry(.52)
        self.assertNotEqual(before,sim.state_hash())

    def test_end_of_step_aperture_semantics_and_roundtrip(self):
        sim=Fluid(Config(nx=48,ny=27,dye_scale=1),make_score())
        with tempfile.TemporaryDirectory() as td:
            for n in range(1,663):
                sim.step()
                if n in (576,577,588,589,660,661):
                    expected={576:0.,577:.065,588:.065,589:.13,660:.455,661:.52}[n]
                    self.assertAlmostEqual(sim.gap,expected)
                    path=Path(td)/f'{n}.npz';sim.save(path)
                    restored=Fluid.load(path)
                    self.assertEqual(sim.state_hash(),restored.state_hash())
                    self.assertEqual(restored.gap,sim.gap)
                    self.assertTrue(np.array_equal(sim.fluid,restored.fluid))

    def test_v1_files_migrate_without_changing_original_bytes(self):
        import hashlib
        for path in sorted((ROOT/'outputs/master/checkpoints').glob('*.npz')):
            with self.subTest(path=path.name),tempfile.TemporaryDirectory() as td:
                before=hashlib.sha256(path.read_bytes()).hexdigest()
                sim=Fluid.load(path)
                out=Path(td)/'migrated.npz';sim.save(out)
                with np.load(out,allow_pickle=False) as z:
                    metadata=json.loads(str(z['metadata']))
                self.assertEqual(metadata.get('format'),'tidal-checkpoint-2')
                again=Fluid.load(out)
                for key in ('u','v','p','dye'):
                    self.assertTrue(np.array_equal(getattr(sim,key),getattr(again,key)))
                self.assertEqual(sim.state_hash(),again.state_hash())
                self.assertEqual(before,hashlib.sha256(path.read_bytes()).hexdigest())

if __name__=='__main__':unittest.main()
