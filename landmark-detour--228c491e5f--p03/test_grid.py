import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from grid import Grid, Landmarks, bfs, search, validate

HERE = Path(__file__).resolve().parent


class GridTests(unittest.TestCase):
    def test_short_second_row_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"ragged.txt"
            path.write_text("...\n.\n")
            proc = subprocess.run([sys.executable, "-B", str(HERE/"detour.py"), "route",
                                   str(path), "--start", "0,0", "--goal", "0,1", "--budget", "1"],
                                  capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("rectangular map", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)

    def test_partial_directed_landmark_tables(self):
        grid = Grid([".>>", "^#^"])
        for k in range(5):
            index = Landmarks(grid, k)
            for source in grid.out:
                truth = bfs(grid.out, source)[0]
                for target in grid.out:
                    distance = truth.get(target)
                    result = search(grid, source, target, index.bound)
                    self.assertTrue(validate(grid, result, source, target, distance))
                    if distance is not None:
                        self.assertLessEqual(index.bound(source, target), distance)

    def test_connected_counterexample(self):
        grid = Grid((HERE/"examples/connected-9x9.txt").read_text().splitlines())
        self.assertEqual(len(bfs(grid.out, 0)[0]), len(grid.out))
        self.assertEqual(len(grid.out), 64)
        s, t = grid.vertex(6,1), grid.vertex(2,5)
        index = Landmarks(grid, 4)
        self.assertEqual(index.scans, 720)
        for estimate, counts in [(grid.manhattan, (8,27)), (index.bound, (16,51))]:
            r = search(grid,s,t,estimate)
            self.assertEqual((r.distance,estimate(s,t)), (8,8))
            self.assertTrue(validate(grid, r, s, t, 8))
            self.assertEqual((r.expanded, r.edge_scans), counts)


if __name__ == "__main__":
    unittest.main()
