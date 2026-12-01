"""Run with python -m unittest -v. No third-party dependencies."""
from contextlib import redirect_stdout, redirect_stderr
import io
from itertools import product
import sys
import tempfile
import unittest
from unittest.mock import patch
from fractions import Fraction as F

from experiment import Storm, stress
from rain import Gauge, main


class TestAudit(unittest.TestCase):
    def test_independent_cell_oracle(self):
        for d,r in product(range(2,6),range(1,4)):
            by_q={}
            for v in product(range(r+1),repeat=d):
                by_q.setdefault(sum(v),[]).append(v)
            for q in range(1,r*d+1):
                g=Gauge((F(0),F(d)),F(q),F(r))
                for a in range(d):
                    for b in range(a+1,d+1):
                        possible=[sum(v[a:b]) for v in by_q[q]]
                        self.assertEqual(g.bounds(a,b)[:2],(min(possible),max(possible)))

    def test_multitip_witness_forward_and_error(self):
        # Vary target through internal, spanning, exact-tip and support edges.
        g=Gauge(tuple(map(F,[-11,7,17,29])),F('0.2'),F('0.025'))
        targets=[(-11,-4),(-3,3),(-11,29),(0,22),(7,17),(18,29),(8,16)]
        for a,b in targets:
            lo,hi,_,uniform,_=g.bounds(a,b)
            for e in (F(1),F(1,20),F(1,10000)):
                for name,edge in (("high",hi),("low",lo)):
                    w=[r for r in g.witness(a,b,e) if r[0]==name]
                    self.assertTrue(all(0<r[3]<=g.cap*3600 for r in w))
                    self.assertTrue(all(x[2]==y[1] for x,y in zip(w,w[1:])))
                    st=Storm.from_steps([r[2]-r[1] for r in w],[r[3] for r in w])
                    self.assertEqual([t+g.tips[0] for t in st.tips(g.bucket)],list(g.tips[1:]))
                    depth=st.rain_at(b-g.tips[0])-st.rain_at(a-g.tips[0])
                    self.assertEqual(depth,(1-e)*edge+e*uniform)

    def test_partial_support_and_terminal_edges(self):
        g=Gauge(tuple(map(F,[5,60,120,123])),F(1),F(1))
        rows=list(g.grid(60,0))
        self.assertEqual([(r[2],r[3],r[-1]) for r in rows],[(5,60,1),(60,120,1),(120,123,1)])
        self.assertEqual(sum(r[-2] for r in rows),3)

    def test_endpoint_attainability_and_exact_witnesses(self):
        gauge=Gauge(tuple(map(F,[0,120,240])),F("0.2"),F(12,3600))
        for a,b,expected in ((0,60,(True,False)),(60,120,(False,True)),
                             (60,180,(False,False)),(0,240,(True,True))):
            self.assertEqual(gauge.attainability(a,b),expected)
            low,high,_,uniform,_=gauge.bounds(a,b)
            rows=list(gauge.witness(a,b,F(1,100),exact_if_attainable=True))
            for name,limit,attained in zip(("low","high"),(low,high),expected):
                trace=[r for r in rows if r[0]==name]
                depth=sum(r[4] for r in trace if a <= r[1] and r[2] <= b)
                self.assertEqual(depth,limit if attained else (99*limit+uniform)/100)
                storm=Storm.from_steps([r[2]-r[1] for r in trace],[r[3] for r in trace])
                self.assertEqual(list(storm.tips(gauge.bucket)),list(gauge.tips[1:]))

    def test_nonjoint_midpoint(self):
        g=Gauge((F(0),F(3)),F(1),F(1))
        self.assertEqual(sum(r[6] for r in g.grid(1,0)),F(3,2))

    def test_validation(self):
        for tips,q,r in [((0,),1,1),((1,1),1,1),((2,1),1,1),((0,1),2,1),((0,1),1,0),((0,1),0,1)]:
            with self.assertRaises(ValueError):
                Gauge(tips,F(q),F(r))
        g=Gauge((F(0),F(1)),F(1),F(1))
        for a,b,e in [(-1,1,1),(0,2,1),(1,1,1),(0,1,0),(0,1,2)]:
            with self.assertRaises(ValueError):
                list(g.witness(a,b,e))
        with self.assertRaises(ValueError):
            list(g.grid(0,0))

    def test_cli_rejects_bad_file_without_csv(self):
        with tempfile.NamedTemporaryFile(mode="w") as tmp:
            for contents in ("tip_s\n0\nNaN\n","seconds\n0\n1\n","tip_s\n0\n1,2\n","tip_s\n0\n0\n"):
                tmp.seek(0)
                tmp.truncate()
                tmp.write(contents)
                tmp.flush()
                out=io.StringIO()
                with patch.object(sys,"argv",["rain","bounds",tmp.name,"--bucket-mm","0.2",
                    "--cap-mm-h","6","--bin-s","60"]),redirect_stdout(out),redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as err:
                        main()
                self.assertEqual(err.exception.code,2)
                self.assertEqual(out.getvalue(),"")

    def test_stress_and_flat_threshold(self):
        self.assertEqual([r[1] for r in stress()],["rejected","miss","miss"])
        st=Storm.from_steps([60,60,60],[12,0,12])
        self.assertEqual(list(st.tips(F(1,5))),[60,180])


if __name__ == "__main__":
    unittest.main()
