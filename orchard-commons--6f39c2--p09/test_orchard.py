import json
import subprocess
import unittest
from pathlib import Path

from oracle import generate, solve

BASE = Path(__file__).resolve().parent


class OrchardProof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.probe = json.loads((BASE / 'evidence/core-probe.json').read_text())
        cls.levels = json.loads(subprocess.check_output(['node', '-p', 'JSON.stringify(require("./levels.js"))'], cwd=BASE))

    def test_reproduce(self):
        # JSON conversion canonicalizes integer solution keys into strings.
        self.assertEqual(json.loads(json.dumps(generate(816))), self.probe)

    def test_published_levels_unique(self):
        for level, expected in zip(self.levels, self.probe, strict=True):
            self.assertEqual(expected['puzzle'], {k:level[k] for k in expected['puzzle']})
            _, solutions, visited = solve(level)
            self.assertEqual(len(solutions), 1)
            self.assertEqual(visited, expected['search_nodes'])

    def test_counterexamples(self):
        _, two, _ = solve(dict(w=2,h=2,quota=2,wells=[0,3],flowers=[1,2]))
        _, zero, _ = solve(dict(w=2,h=2,quota=2,wells=[0,3],flowers=[]))
        self.assertEqual(len(two), 2)
        self.assertEqual(len(zero), 0)

    def test_independent_flood_check(self):
        subprocess.run(['node','test_engine.js'], cwd=BASE, check=True)


if __name__ == '__main__':
    unittest.main()
