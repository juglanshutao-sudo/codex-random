import copy
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from audit import check_optimum, verify
from experiments.validate import greedy
from model import charge, InputError, parse, read_json
from optimizer import solve, CapacityError

ROOT = Path(__file__).resolve().parents[1]
P = dict(ra_deg=0, dec_deg=0)


def target(name, exposure, windows, priority=1, ra=0, dec=0):
    return dict(id=name, pointing=dict(ra_deg=ra, dec_deg=dec), exposure_s=exposure,
                priority=priority, windows=windows)


def manifest(ts, end=10, budget=0, rate=3600):
    return dict(night_s=end, start=P.copy(), slew_budget_arcsec=budget, slew_rate_arcsec_s=rate, targets=ts)


class Nights(unittest.TestCase):
    def schedule(self, data):
        night = parse(data)
        plan = solve(night)
        verify(night, plan)
        check_optimum(night, plan)
        return plan

    def test_greedy_trap(self):
        d = manifest([target("Long",10,[[0,10]],9),target("Short1",5,[[0,5]],6),
                      target("Short2",5,[[5,10]],6)])
        self.assertEqual(self.schedule(d)["priority"], 12)
        self.assertEqual(greedy(parse(d))[0], 9)

    def test_pareto_tradeoff(self):
        night = manifest([target("A",1,[[0,35]],ra=1),target("B",1,[[10,35]],ra=358),
                          target("C",1,[[0,35]],ra=3),target("D",1,[[20,35]],ra=6)],
                         end=35, budget=36000)
        p = self.schedule(night)
        self.assertEqual(p["priority"], 4)
        self.assertGreaterEqual(p["search"]["largest_front"], 2)

    def test_time_tie_erased_by_wait(self):
        p = self.schedule(manifest([target("A",1,[[1,8]]),target("B",1,[[0,8]]),
                                    target("C",1,[[0,8]]),target("D",1,[[9,10]])]))
        self.assertEqual(p["route"], list("ABCD"))

    def test_empty_nights(self):
        self.assertEqual(self.schedule(manifest([],end=0))["timeline"], [])
        self.assertEqual(self.schedule(manifest([]))["timeline"], [dict(kind="idle",start_s=0,end_s=10)])

    def test_window_boundaries(self):
        p = self.schedule(manifest([target("touch",5,[[2,5],[5,8]]), target("fit",4,[[6,10]]),
                                    target("none",2,[])]))
        self.assertEqual((p["route"],p["finish_s"]), (["fit"],10))

    def test_budget_edges_and_round_up(self):
        t = target("wrap",1,[[0,10]],ra=359.9996)
        p = self.schedule(manifest([t], budget=2, rate=1))
        self.assertEqual((p["slew_arcsec"], p["finish_s"]), (2,3))
        self.assertEqual(self.schedule(manifest([t], budget=1))["route"], [])

    def test_alternate_loses_route_tie(self):
        p = self.schedule(manifest([target("Z",10,[[0,10]]),target("A",10,[[0,10]])]))
        self.assertEqual((p["route"], p["omissions"][0]["priority_cost"]), (["A"],0))

    def test_separate_unsorted_windows_and_duplicates(self):
        t = target("follow",3,[[6,10],[1,4],[1,4]])
        p = self.schedule(manifest([t]))
        self.assertEqual(p["timeline"][1]["window_index"],1)
        self.assertEqual(p["finish_s"],4)

    def test_geometry_known_values(self):
        for a,b,answer in [((1,0),(359,0),7200),((4,90),(205,90),0),((0,-90),(1,90),648000),
                           ((45,12),(225,-12),648000),((12,30),(12,30),0),
                           ((0,0),(1/3600,0),1),((0,0),(1.001/3600,0),2)]:
            self.assertEqual(charge(a,b),answer)

    def test_geometry_against_spherical_inverse(self):
        rng = random.Random(122)
        for _ in range(2000):
            r1,r2 = [rng.uniform(0,360) for _ in range(2)]
            d1,d2 = [rng.uniform(-90,90) for _ in range(2)]
            a,b,d = map(math.radians, (d1,d2,r2-r1))
            y = math.hypot(math.cos(b)*math.sin(d),math.cos(a)*math.sin(b)-math.sin(a)*math.cos(b)*math.cos(d))
            x = math.sin(a)*math.sin(b) + math.cos(a)*math.cos(b)*math.cos(d)
            self.assertEqual(charge((r1,d1),(r2,d2)), math.ceil(round(math.degrees(math.atan2(y,x))*3600,8)))

    def test_bad_input(self):
        t = target("T",2,[[0,10]])
        cases = [manifest([t,t]),manifest([target("???",1,[])]),manifest([target("B",True,[])]),
                 manifest([target("N",1,[[6,5]])]),manifest([target("P",1,[],ra=float("nan"))]),
                 manifest([t],rate=0),manifest([t]*16),dict(manifest([t]), typo=4)]
        for d in cases:
            with self.subTest(d=d), self.assertRaises(InputError):
                parse(d)

    def test_capacity_stops_without_result(self):
        with self.assertRaisesRegex(CapacityError, "no complete optimum"):
            solve(parse(manifest([target("A",2,[[0,10]])])), label_limit=1)

    def test_replay_rejects_corruption(self):
        night = parse(read_json(ROOT/"examples"/"wrap-night.json"))
        plan = solve(night)
        def mutation(index, key, value):
            p = copy.deepcopy(plan)
            p["timeline"][index][key] = value
            return p
        errors = [mutation(0,"arcsec",10),mutation(0,"from_id","ghost"),mutation(1,"end_s",90),
                  mutation(2,"window_index",True),mutation(2,"target","Echo"),
                  {**plan,"route":list(reversed(plan["route"]))},{**plan,"manifest_sha256":"bad"},
                  {**plan,"priority":True},{**plan,"finish_s":0},{**plan,"timeline":[]}]
        for p in errors:
            with self.assertRaises(InputError):
                verify(night,p)
        p = copy.deepcopy(plan)
        p["omissions"][0]["best_with_priority"] += 1
        with self.assertRaisesRegex(InputError, "diagnosis"):
            check_optimum(night,p)

    def test_cli_saved_checked_and_invalid_write_preserved(self):
        def cli(*args):
            return subprocess.run([sys.executable,"-B",str(ROOT/"night_queue.py"),*map(str,args)],
                                  text=True,capture_output=True)
        with tempfile.TemporaryDirectory() as temp:
            d,p = Path(temp)/"night.json",Path(temp)/"plan.json"
            d.write_text(json.dumps(manifest([target("object",5,[[2,7]])])))
            self.assertEqual(cli("plan",d,"-o",p).returncode,0)
            result = cli("check",d,p,"--oracle")
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn("PASS optimality",result.stdout)
            self.assertEqual(cli("plan",d,"-o",d).returncode,2)
            saved = p.read_bytes()
            d.write_text('{"night_s":2,"night_s":3}')
            failure = cli("plan",d,"-o",p)
            self.assertIn("duplicate JSON",failure.stderr)
            self.assertEqual(failure.returncode,2)
            self.assertEqual(p.read_bytes(),saved)


if __name__ == "__main__":
    unittest.main()
