import unittest
from dataclasses import replace
from random import Random

from cases import family, random_case
from oracles import all_pairs, enumeration
from schedule import Job, indexed, plain_wis, solve, validate, value


class Tests(unittest.TestCase):
    def test_all_subsets_and_invariances(self):
        for seed in range(64):
            jobs, setup = random_case(seed, 12, 4, 16)
            best = enumeration(jobs, setup)
            self.assertEqual(best, value(indexed(jobs, setup)))
            self.assertEqual(best, all_pairs(jobs, setup))
            self.assertEqual(best, solve(jobs[::-1], setup)["schedules"]["exact"]["value"])
            mirrored = [replace(j, start=-j.end, end=-j.start) for j in jobs]
            self.assertEqual(best, value(indexed(mirrored, list(zip(*setup)))))
            for name, path in solve(jobs, setup)["schedules"].items():
                self.assertLessEqual(path["value"], best, (seed, name))
                lookup = {j.id: j for j in jobs}
                seq = [lookup[k] for k in path["path"]]
                self.assertEqual(path["value"], sum(j.value for j in seq))
                self.assertTrue(all(a.end + setup[a.color][b.color] <= b.start for a,b in zip(seq, seq[1:])))
            self.assertEqual(value(indexed(jobs, [[0]*4 for _ in range(4)])), value(plain_wis(jobs)))

    def test_bridge_and_direction(self):
        jobs, setup = family("bridge")
        self.assertEqual(value(indexed(jobs, setup)), 13)
        self.assertEqual(value(indexed([jobs[0],jobs[2]],setup)), 6)
        setup[0][1] = 4
        self.assertEqual(value(indexed(jobs, setup)), 7)

    def test_boundary_and_ties(self):
        for setup, expected in [(2, 7),(3, 4)]:
            jobs = [Job("a", 1, 3, 3, 0), Job("b", 5, 9, 4, 1)]
            self.assertEqual(value(indexed(jobs,[[0,setup],[0,0]])), expected)
        jobs = [Job("b", 0, 1, 4, 0), Job("a", 0, 1, 4, 0)]
        self.assertEqual(indexed(jobs,[[0]])[0].id, "a")
        self.assertEqual(solve([],[[0]])["schedules"]["repair"]["value"], 0)

    def test_families(self):
        for m in [4,8,16,32]:
            for name in ["premium", "singleton"]:
                jobs, setup = family(name,m,8)
                scores = {k:v["value"] for k,v in solve(jobs, setup)["schedules"].items()}
                if name == "premium":
                    self.assertEqual(scores, dict(exact=m*8+m//2, repair=m//2*9,
                                                  density=m*8+m//2, weight=m*8+m//2))
                else:
                    self.assertEqual(scores, dict(exact=m*8, repair=(m-1)*8, density=9, weight=9))

    def test_invalid(self):
        for jobs, matrix in [([],[]),([],[[0,-1],[2,0]]),([],[[1]]),
                             ([Job("a",0,0,1,0)],[[0]]),([Job("x",0,1,3,0)]*2,[[0]])]:
            with self.assertRaises(ValueError):
                validate(jobs,matrix)


if __name__ == "__main__":
    unittest.main()
