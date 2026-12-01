import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import silhouette as s


class GeometryChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.k=s.Kernel(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_depth_and_winding_independence_of_mask(self):
        xy=np.array([[1,1],[6,1],[1,6]])
        p=np.vstack([np.c_[xy,np.zeros(3)],np.c_[xy,np.ones(3)]])
        f=np.array([[0,1,2],[3,5,4]],np.int32)
        own=np.empty((8,8),np.int32)
        self.k.lib.raster(p,f,2,8,own)
        self.assertEqual(own[2,2],1)
        self.assertEqual(own[7,7],-1)
        self.assertEqual((own>=0).sum(),15)

    def test_surface_exact_plane_edge_and_corner(self):
        p=np.array([[0,0,0],[2,0,0],[0,2,0]],float)
        f=np.array([[0,1,2]],np.int32)
        pts=np.array([[.5,.5,2],[-1,.5,0],[-2,0,0]],float)
        out=np.empty(len(pts))
        self.k.lib.surface(p,f,1,pts,3,out)
        np.testing.assert_allclose(out,[2,1,2])

    def test_families_are_closed_and_oriented(self):
        for family in s.FAMILIES:
            p,f=s.generated(family,3)
            self.assertEqual(s.topology(p,f),0 if family in ("braid","ridge") else 2)

    def test_exact_budget_identity_locked_and_unreachable(self):
        p,f=s.generated("pod",1); p=s.frame(p)
        used,g=s.reduced(self.k,p,f,[5,67],108)
        self.assertEqual(len(g),108)
        self.assertEqual(s.topology(p[used],g),2)
        self.assertTrue({5,67}.issubset(used))
        full,h=s.reduced(self.k,p,f,[],len(f))
        np.testing.assert_array_equal(full,np.arange(len(p)))
        np.testing.assert_array_equal(h,f)
        with self.assertRaisesRegex(ValueError,"unreachable"):
            s.reduced(self.k,p,f,list(range(len(p))),108)

    def test_matched_lock_count_and_distinct_view_priority(self):
        p,f=s.generated("pod",2)
        votes=np.zeros((6,len(p)),int)
        votes[0,1]=999; votes[:2,8]=1
        locks=s.locksets(p,f,votes,1/len(p))
        self.assertEqual(locks["silhouette"],[8])
        self.assertEqual([len(locks[m]) for m in s.METHODS],[0,1,1,1])
        self.assertTrue(all(len(v)==0 for v in s.locksets(p,f,votes,0).values()))

    def test_standalone_seeds_reproduce_benchmark_cases(self):
        for n,(family,v) in enumerate((f,j) for f in s.FAMILIES for j in range(4)):
            self.assertEqual(s.generated_case(family,v)[-1],s.SEED+n)

    def test_obj_roundtrip_and_input_validation(self):
        p,f=s.generated("ridge",1)
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/"x.obj"
            s.write_obj(target,p,f)
            a,b=s.read_obj(target)
            np.testing.assert_array_equal(a,p); np.testing.assert_array_equal(b,f)
            target.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf -3 -2 -1\n")
            _,b=s.read_obj(target)
            np.testing.assert_array_equal(b,[[0,1,2]])
            target.write_text("v 0 0 0\nf 0 0 0\n")
            with self.assertRaisesRegex(ValueError,"line 2"):
                s.read_obj(target)
        with self.assertRaisesRegex(ValueError,"manifold edges"):
            s.topology(p,f[1:])
        with self.assertRaisesRegex(ValueError,"duplicate faces"):
            s.topology(p,np.vstack([f,f[0]]))

    def test_vertex_link_rejects_bowtie(self):
        a=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1],[-1,0,0],[0,-1,0],[0,0,-1]],float)
        t=np.array([[0,1,2],[0,2,3],[0,3,1],[1,3,2]],np.int32)
        q=t.copy();q[q>0]+=3
        with self.assertRaisesRegex(ValueError,"vertex link"):
            s.topology(a,np.vstack([t,q]))

    def test_camera_and_error_controls(self):
        a=np.array(s.cameras())
        np.testing.assert_allclose(np.linalg.norm(a,axis=1),1.)
        self.assertTrue(np.max(np.abs(a[6:]))<.99999)
        m=np.zeros((50,50),bool);m[10:40,10:40]=1;m[20:30,20:30]=0
        ref=s.boundary(m)
        self.assertEqual(s.contour_error(ref,ref),0)
        self.assertGreater(s.contour_error(ref,s.boundary(np.roll(m,3,axis=1))),0)

    def test_failure_does_not_replace_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"result"; dest.mkdir(); sentinel=dest/"original"
            sentinel.write_text("preserved")
            with mock.patch.object(sys,"argv",["silhouette","compare","--family","ridge","--out",str(dest)]):
                with self.assertRaises(SystemExit):
                    s.main()
            self.assertEqual(sentinel.read_text(),"preserved")

    def test_gain_undefined_when_identity_baseline(self):
        rows=[dict(mesh=f"{f}-{v}",method=m,pixels=z,held_out=0.,surface=0.)
              for f in s.FAMILIES for v in range(4) for m in s.METHODS for z in (64,32)]
        result=s.statistics(rows,64)
        self.assertIsNone(result["measurements"]["64"]["gain"])
        self.assertEqual(result["measurements"]["64"]["decision"],"undefined")


if __name__=="__main__":
    unittest.main()
