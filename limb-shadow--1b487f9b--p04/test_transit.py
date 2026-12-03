import json
import math
import subprocess
import sys
import unittest
from applicability import radius_interval, small_planet_k
from reference import strip_reference
from transit import central_depth, geometry, infer_uniform, measure, radial_quadrature, ring_depth, uniform_depth


class TransitTest(unittest.TestCase):
    def test_uniform_branches(self):
        for k in (.04,.08,.16,.9,1.):
            for b in (0.,.001,.4,1-k,1.,1+k-.0001,1+k,2.7):
                with self.subTest(k=k,b=b):
                    self.assertLess(abs(radial_quadrature(b,k,0,256)-uniform_depth(b,k)),5e-8)

    def test_central_formula(self):
        for k in (.01,.08,.49,.99,1.):
            for u in (0.,.6,1.):
                self.assertLess(abs(radial_quadrature(0.,k,u,256)-central_depth(k,u)),5e-8)

    def test_independent_strips(self):
        for k,b,u in [(.08,0,.6),(.08,.97,.6),(.25,.25,1.),(.8,.95,.7),(.01,1.0099,1.)]:
            with self.subTest(k=k,b=b,u=u):
                self.assertLess(abs(ring_depth(b,k,u,256)-strip_reference(b,k,u)),5e-8)

    def test_falsification(self):
        self.assertTrue(11 < measure(.08,0.,.6,64)['bias_pct'] < 12.5)
        self.assertTrue(-19 < measure(.08,.97,.6,64)['bias_pct'] < -17.)
        grazing = measure(.08,.97,0.,64)
        self.assertLess(abs(grazing['bias_pct']),.001)
        self.assertLess(grazing['naive_bias_pct'],-10.)

    def test_inverse_intervals_and_full_cover(self):
        self.assertAlmostEqual(infer_uniform(1.3,0.).high,.3)
        self.assertIsNone(infer_uniform(1.3,0.).value)
        self.assertEqual(infer_uniform(.7,0.).value,0.)
        self.assertEqual(infer_uniform(0.,1.).low,1.)
        self.assertIsNone(infer_uniform(0.,1.).high)
        self.assertEqual(measure(1.,0,.5,64)['depth'],1.)

    def test_inverse_near_external_contact(self):
        for eps in (1e-4,1e-7,1e-10):
            z = 1.08-eps
            depth = uniform_depth(z,.08)
            self.assertGreater(depth,0)
            self.assertAlmostEqual(infer_uniform(z,depth).value,.08,places=12)

    def test_tiny_overlap_above_unit_radius(self):
        k, z = 3e-16, 1.0000000000000002
        for u in (0., .6):
            result = measure(k,z,u,64)
            self.assertEqual(result['geometry'], 'partial')
            self.assertEqual(result['inference_status'], 'unique')
            self.assertGreater(result['depth'], 0.)
        result = measure(k,z,0.,64)
        self.assertAlmostEqual(result['depth']/6.86967513558e-33,1,places=10)
        self.assertAlmostEqual(result['inferred_k']/k,1,places=12)
        self.assertEqual(measure(z-1,z,0.,64)['inference_status'], 'zero_depth_interval')

    def test_skinny_crescent_physics_and_85_digit_reference(self):
        k,b = .16,1.16
        expected = {0.:1.69372188137673625e-25,.3:1.31733924536242943e-25,
                    .6:8.46860950344545899e-26,.9:2.4196028532155267e-26,
                    1.:1.93123554657281153e-33}
        width = k-(b-1)
        area = uniform_depth(b,k)
        for u,truth in expected.items():
            row = measure(k,b,u,64)
            self.assertLess(abs(row['depth']/truth-1),1e-7)
            for n in (8,32,64,256):
                ratio = ring_depth(b,k,u,n)/area
                lower = (1-u)/(1-u/3)
                upper = ((1-u)+u*math.sqrt(width*(2-width)))/(1-u/3)
                self.assertLessEqual(lower-2e-15,ratio)
                self.assertLessEqual(ratio,upper+2e-15)
            if u:
                self.assertEqual(row['inference_status'],'radius_precision_limit')
                lo,hi=row['k_low'],row['k_high']
                self.assertEqual(math.nextafter(lo,math.inf),hi)
                self.assertLessEqual(uniform_depth(b,lo),row['depth'])
                self.assertGreaterEqual(uniform_depth(b,hi),row['depth'])

    def test_float_contact_has_no_tolerance_zone(self):
        from fractions import Fraction
        b = math.nextafter(1.,math.inf)
        d = b-1.
        for k in (2e-16,math.nextafter(d,0.),d,math.nextafter(d,math.inf),3e-16,.08):
            width = 1+Fraction(k)-Fraction(b)
            wanted = 'partial' if width>0 else 'outside' if width<0 else 'external_contact'
            row = measure(k,b,.6,64)
            self.assertEqual(row['geometry'],wanted)
            self.assertEqual(row['depth']>0,width>0)
        for k,z,correct in [(.08,1.08,'outside'),(.16,1.16,'partial'),(.125,1.125,'external_contact')]:
            self.assertEqual(geometry(z,k),correct)

    def test_branch_labels(self):
        for z,label in [(0.,'concentric'),(.2,'planet_inside'),(1.-.08,'partial'),
                        (1.,'partial'),(1.+.08,'outside'),(1.1,'outside')]:
            self.assertEqual(geometry(z,.08),label)
        self.assertEqual(geometry(.875,.125),'internal_contact')
        self.assertEqual(geometry(1.125,.125),'external_contact')

    def test_review_tiny_and_near_full(self):
        for k,b,u,n in [(.99999,0,0,8),(.99999999,0,0,64),(.999999,1e-6,0,8),
                        (1e-9,.7,0,64),(1e-9,.5,0,64),(1e-9,.5,.6,64)]:
            row = measure(k,b,u,n)
            ref = k*k*(1-u+u*math.sqrt(1-b*b))/(1-u/3)
            self.assertEqual(row['inference_status'],'unique')
            self.assertLess(abs(row['depth']/ref-1),1e-8)
        almost = measure(.9999999999,1e-10,.1,64)
        self.assertEqual(almost['inference_status'],'unique')
        self.assertTrue(1.85e-10 < almost['visible_flux'] < 1.88e-10)
        self.assertTrue(.9999999998 < almost['inferred_k'] < 1.)

    def test_precision_is_distinct_from_true_endpoints(self):
        for k,b,u in [(1.,1e-20,1.),(1e-200,.5,.6)]:
            row = measure(k,b,u,64)
            self.assertEqual(row['inference_status'],'precision_limit')
            self.assertIsNone(row['k_low'])
            self.assertIsNone(row['inferred_k'])
        self.assertGreater(measure(1.,1e-20,1.,64)['visible_flux'],0)
        self.assertEqual(measure(1.,0,1,64)['inference_status'],'full_coverage_interval')
        self.assertEqual(measure(.08,1.08,.6,64)['inference_status'],'zero_depth_interval')
        tiny = measure(1e-110,1.,.6,64)
        self.assertEqual(tiny['geometry'],'partial')
        self.assertAlmostEqual(tiny['depth']/1e-220,.25,places=7)
        self.assertAlmostEqual(tiny['inferred_k']/1e-110,math.sqrt(.5),places=7)

    def test_point_intensity_scope(self):
        for k,b,u in [(.02,.98,.6),(.08,.92,.6),(.005,.995,.9)]:
            depth = strip_reference(b,k,u)
            k_ref = small_planet_k(depth,b,u)
            projected = small_planet_k(ring_depth(b,k,u,256),b,u)
            self.assertLess(abs(projected-k_ref)/k,1e-6)
            self.assertEqual(abs(k_ref/k-1)<=.005, k==.02)
        self.assertAlmostEqual(small_planet_k(.08**2,.92,0.),.08)

    def test_measurement_interval_geometry_and_nesting(self):
        for b in (0.,.97,1.075,1.079,1.08):
            d = ring_depth(b,.08,.6,256)
            exact = infer_uniform(b,d)
            previous = radius_interval(b,d,0.)
            self.assertEqual(previous['allowed_k_low'],exact.low)
            self.assertEqual(previous['allowed_k_high'],exact.high)
            for half in (1.,20.,100.):
                current = radius_interval(b,d,half)
                self.assertLessEqual(current['allowed_k_low'],previous['allowed_k_low'])
                self.assertGreaterEqual(current['allowed_k_high'],previous['allowed_k_high'])
                self.assertAlmostEqual(uniform_depth(b,current['allowed_k_low']),current['depth_low'],places=13)
                self.assertAlmostEqual(uniform_depth(b,current['allowed_k_high']),current['depth_high'],places=13)
                previous = current
        d = ring_depth(1.079,.08,.6,256)
        self.assertFalse(radius_interval(1.079,d,1.)['zero_compatible'])
        self.assertTrue(radius_interval(1.079,d,20.)['zero_compatible'])
        self.assertIsNone(radius_interval(0.,1.,20.)['allowed_k_high'])

    def test_measurement_cli(self):
        cmd = [sys.executable,'-B','experiment.py','measure','--b','1.079','--precision-ppm']
        ok = subprocess.run(cmd+['20'],capture_output=True,check=True)
        result = json.loads(ok.stdout)
        self.assertEqual(result['inference_status'],'unique')
        self.assertEqual(result['measurement']['allowed_k_low'],0.)
        for bad in ('nan','-1','1000001'):
            self.assertEqual(subprocess.run(cmd+[bad],capture_output=True).returncode,2)

    def test_cli_inputs(self):
        for flag,val in [('--b','nan'),('--k','0'),('--u','1.2'),('--n','9'),('--b','-1')]:
            p = subprocess.run([sys.executable,'-B','experiment.py','measure',flag,val],capture_output=True)
            self.assertEqual(p.returncode,2)
        p = subprocess.run([sys.executable,'-B','experiment.py','measure','--b','1.2'],capture_output=True,check=True)
        self.assertIsNone(json.loads(p.stdout)['inferred_k'])

if __name__ == '__main__':
    unittest.main()
