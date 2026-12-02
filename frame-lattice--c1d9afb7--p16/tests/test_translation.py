import json
import unittest

from test_lattice import run


def shifted(offset, units="m-N-Pa", stable=False):
    # Keep model inputs as integers, preserving every length before conversion.
    factor = 1000 if units=="mm-N-MPa" else 1
    local = {"a":(0,0), "b":(1,1), "c":(2,0 if stable else 2)}
    nodes = {n:[factor*(offset+x),factor*y] for n,(x,y) in local.items()}
    members = {name:{"nodes":list(name),"E":100/(factor*factor),"A":.2*factor*factor}
               for name in ("ab","bc")}
    return {"units":units,"nodes":nodes,"members":members,"supports":{"a":"xy","c":"xy"},
            "cases":{"down":{"b":[0,-1]}}}


class Translation(unittest.TestCase):
    def test_collinear_unchanged_by_translation_and_units(self):
        for offset in (0,2**50,2**53,10**100):
            for units in ("m-N-Pa","mm-N-MPa"):
                with self.subTest(offset=offset,units=units):
                    code,out = run(shifted(offset,units))
                    error=json.loads(out)
                    self.assertEqual(code,2,error)
                    self.assertEqual(error["kind"],"mechanism")
                    self.assertEqual((error["rank"],error["nullity"]),(1,1))

    def test_stable_v_preserves_displacements_and_moments(self):
        for units in ("m-N-Pa","mm-N-MPa"):
            code,out = run(shifted(0,units,True))
            self.assertEqual(code,0,out)
            base=json.loads(out)["cases"]["down"]
            self.assertLess(abs(base["moment_residual_Nm"]),1e-14)
            for offset in (2**50,2**53,10**100):
                with self.subTest(offset=offset,units=units):
                    code,out = run(shifted(offset,units,True))
                    self.assertEqual(code,0,out)
                    case=json.loads(out)["cases"]["down"]
                    self.assertEqual(case,base)

    def test_out_of_range_span(self):
        data=shifted(0)
        data["nodes"]["c"][0]=10**360
        code,out=run(data)
        self.assertEqual(code,2)
        self.assertEqual(json.loads(out)["kind"],"coordinate_range")

    def test_review_triangle_and_distant_second_component(self):
        from test_lattice import model
        data=model()
        data["nodes"]={"A":[0,0],"B":[9,0],"C":[4,7]}
        data["cases"]={"press":{"C":[180,-450]}}
        code,out=run(data)
        self.assertEqual(code,0,out)
        reference=json.loads(out)["cases"]["press"]
        self.assertAlmostEqual(reference["axial_N"]["AB"],242.85714285714286)
        # A separate supported near-origin element keeps the moment origin local while
        # moving the whole triangle very far away from it in both axes.
        for offset in (2**54,2**70):
            moved={k:[x+offset,y-offset] for k,(x,y) in {"A":[0,0],"B":[9,0],"C":[4,7]}.items()}
            data["nodes"]={"P":[0,0],"Q":[1,0],**moved}
            data["members"]["PQ"]={"nodes":["P","Q"],"E":100,"A":1}
            data["supports"].update({"P":"xy","Q":"xy"})
            code,out=run(data)
            self.assertEqual(code,0,out)
            ans=json.loads(out)["cases"]["press"]
            for name in ("AB","AC","BC"):
                self.assertEqual(ans["axial_N"][name],reference["axial_N"][name])
            for name in moved:
                for field in ("reaction_N","displacement_m"):
                    self.assertEqual(ans[field][name],reference[field][name])
            # Check global moment independently with exact integral point coordinates.
            from fractions import Fraction
            forces={n:list(r) for n,r in ans["reaction_N"].items()}
            for n,f in data["cases"]["press"].items():
                forces[n]=[a+b for a,b in zip(forces[n],f)]
            expected=float(sum(x*Fraction(forces[n][1])-y*Fraction(forces[n][0])
                               for n,(x,y) in data["nodes"].items()))
            self.assertEqual(ans["moment_residual_Nm"],expected)
