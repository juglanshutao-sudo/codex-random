import unittest
from house import hamilton, webster_path

class FormulaTests(unittest.TestCase):
    def test_even_split_cutoff_tie(self):
        self.assertEqual(hamilton((1, 1, 1), 4), ((2, 1, 1), (1, 1, 1), "cutoff"))
    def test_exact_allocation(self):
        self.assertEqual(hamilton((1, 2, 3), 6), ((1, 2, 3), (0, 0, 0), "other"))
    def test_webster_tie(self):
        self.assertEqual(webster_path((1, 1, 1), 4)[4], (2, 1, 1))
    def test_known_hamilton(self):
        self.assertEqual(hamilton((2560, 3315, 995, 5012), 20)[0], (4, 6, 2, 8))

    def test_large_integer_and_scale_invariance(self):
        w = (10**70+1, 10**70+2, 10**70+3)
        self.assertEqual(hamilton(w, 1)[0], (0, 0, 1))
        self.assertEqual(webster_path(w, 1)[-1], (0, 0, 1))
        for h in range(32):
            self.assertEqual(hamilton((1, 3, 5), h)[0], hamilton((2, 6, 10), h)[0])
    def test_zero_and_first_seat(self):
        self.assertEqual(webster_path((5, 20, 9), 1), [(0, 0, 0), (0, 1, 0)])
        self.assertEqual(hamilton((5, 20, 9), 0)[0], (0, 0, 0))
    def test_invalid_input_and_output_protection(self):
        from pathlib import Path
        import subprocess
        import sys
        import tempfile
        cli = str(Path(__file__).with_name("census.py"))
        for args in (("case", "0", "2", "5", "8"), ("case","1","1","1","-1"),
                     ("case","x","1","1","3")):
            result = subprocess.run([sys.executable, "-B", cli, *args], capture_output=True)
            self.assertEqual(result.returncode, 2)
        with tempfile.TemporaryDirectory() as directory:
            guard = Path(directory) / "summary.json"
            guard.write_text("keep")
            result = subprocess.run([sys.executable, "-B", cli, "census", directory], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(guard.read_text(), "keep")
