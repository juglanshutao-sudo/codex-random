import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from bragg import main
from diamond_symmetry import POINTS, eighth_amplitude, little_group, orbit, rotate, transform

HERE = Path(__file__).resolve().parent

class CertificateTests(unittest.TestCase):
    def test_explicit_glide(self):
        r,t=(1,2,-3),(2,2,2)
        self.assertEqual({transform(r,t,p) for p in POINTS},POINTS)
        self.assertEqual(rotate(r,(2,0,0)),(2,0,0))
        self.assertIn((r,t,4),list(little_group((2,0,0))))

    def test_friedel_pair(self):
        bonds=orbit((1,1,1))
        self.assertEqual(eighth_amplitude((-2,-2,-2),bonds),(0,0,16,0))
        self.assertEqual(eighth_amplitude((-2,0,0),bonds),(0,0,0,0))

    def test_cli_scope(self):
        argv=["inspect",str(HERE/"examples/diamond.json"),"2","2","2"]
        stream=io.StringIO()
        with redirect_stdout(stream):
            main(argv)
        self.assertIn("no systematic zero",stream.getvalue())
        stream=io.StringIO()
        with redirect_stdout(stream):
            main(argv+["--weight","2=0"])
        self.assertNotIn("diamond symmetry",stream.getvalue())
        self.assertIn("allowed",stream.getvalue())

if __name__ == "__main__":
    unittest.main(verbosity=2)
