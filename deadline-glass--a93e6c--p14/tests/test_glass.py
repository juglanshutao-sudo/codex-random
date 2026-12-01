import json
import random
from collections import Counter
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import MAX_JOBS, account, first_difference, load_json, simulate, snapshot
from tick_model import run as tick_run


def task(name="P", c=1, t=4, d=4, p=1, o=0):
    return dict(id=name, execution=c, period=t, deadline=d, priority=p, offset=o)


def scenario(*tasks, horizon=10):
    return dict(horizon=horizon, tasks=list(tasks))


class Simulator(unittest.TestCase):
    def check_oracle(self, spec, policy):
        cpu, jobs, misses = tick_run(spec, policy)
        tr = simulate(spec, policy)
        cursor, occupied = 0, []
        for seg in tr["segments"]:
            self.assertEqual(seg["start"], cursor)
            self.assertGreater(seg["end"], cursor)
            occupied.extend([seg["job"]] * (seg["end"] - cursor))
            cursor = seg["end"]
        self.assertEqual(cursor, spec["horizon"])
        self.assertEqual(cpu, occupied)
        self.assertEqual(set(jobs), {j["id"] for j in tr["jobs"]})
        for j in tr["jobs"]:
            other = jobs[j["id"]]
            self.assertEqual((j["remaining"], j["release"], j["deadline"], j["finish"]),
                             (other["left"], other["start"], other["due"], other["finish"]))
            response = None if other["finish"] is None else other["finish"] - other["start"]
            self.assertEqual(j["response"], response)
            self.assertEqual(j["miss_remaining"], misses.get(j["id"], (None, None))[1])
        self.assertEqual({e["job"]: (e["t"], e["remaining"]) for e in tr["events"] if e["kind"] == "miss"}, misses)
        first_tick = min((x[0] for x in misses.values()), default=None)
        self.assertEqual({e["job"] for e in tr["first_misses"]}, {n for n, x in misses.items() if x[0] == first_tick})
        received = Counter()
        budgets = {t["id"]: t["execution"] for t in spec["tasks"]}
        for t in range(spec["horizon"] + 1):
            current, queue = snapshot(tr, t)
            self.assertEqual(current, cpu[t] if t < len(cpu) else None)
            oracle_ready = {n: budgets[j["task"]] - received[n] for n, j in jobs.items()
                            if j["start"] <= t and (j["finish"] is None or j["finish"] > t)}
            self.assertEqual({r["job"]: r["remaining"] for r in queue}, oracle_ready)
            if current:
                self.assertEqual(queue[0]["job"], current)
                received[current] += 1

    def test_500_seeded_scenarios_two_policies(self):
        rng = random.Random(14141)
        for case in range(500):
            tasks = [task(chr(65+i), rng.randint(1, 8), rng.randint(1, 12), rng.randint(1, 16),
                          rng.randint(0, 2), rng.randint(0, 10)) for i in range(rng.randint(1, 5))]
            spec = scenario(*tasks, horizon=rng.randint(1, 32))
            for pol in ("edf", "fp"):
                with self.subTest(case=case, spec=spec, policy=pol):
                    self.check_oracle(spec, pol)

    def test_horizon_completion_meets_deadline_and_no_release(self):
        spec = scenario(task(c=3, t=3, d=3), horizon=6)
        tr = simulate(spec, "fp")
        self.assertEqual([(e["kind"],e["job"]) for e in tr["events"] if e["t"] == 3],
                         [("complete","P#1"),("deadline_met","P#1"),("release","P#2"),("dispatch","P#2")])
        self.assertEqual([e["kind"] for e in tr["events"] if e["t"] == 6], ["complete", "deadline_met"])
        self.assertEqual(snapshot(tr, 6), (None, []))

    def test_simultaneous_misses_and_truncation(self):
        spec = scenario(task("C",4,7,2), task("A",4,10,2), task("B",4,12,2), horizon=2)
        for pol in ("fp", "edf"):
            tr = simulate(spec, pol)
            self.assertEqual([(e["job"], e["remaining"]) for e in tr["first_misses"]],
                             [("A#1",2),("B#1",4),("C#1",4)])
            self.assertEqual([r["job"] for r in snapshot(tr, 2)[1]], ["A#1","B#1","C#1"])
            self.assertTrue(all(j["response"] is None for j in tr["jobs"]))

    def test_overlapping_instances_and_service_evidence(self):
        tr = simulate(scenario(task(c=5,t=2,d=4), horizon=10), "edf")
        self.assertEqual([(e["job"],e["t"],e["remaining"]) for e in tr["events"] if e["kind"] == "miss"],
                         [("P#1",4,1),("P#2",6,4),("P#3",8,5),("P#4",10,5)])
        self.assertEqual([j["response"] for j in tr["jobs"]], [5,8,None,None,None])
        stop, ledger = account(tr, tr["jobs"][1])
        self.assertEqual((stop,dict(ledger)), (6,{"P#1":3,"P#2":1}))

    def test_sparse_horizon_uses_five_boundaries(self):
        spec = scenario(task(o=900_000_000, t=10**9, c=1, d=17), horizon=10**9)
        tr = simulate(spec, "edf")
        self.assertEqual(tr["boundaries"], 5)
        self.assertEqual([(s["start"],s["end"]) for s in tr["segments"]],
                         [(0,900_000_000),(900_000_000,900_000_001),(900_000_001,10**9)])

    def test_no_release_and_observation_end(self):
        spec = scenario(task(o=4), horizon=4)
        tr = simulate(spec, "edf")
        self.assertEqual(tr["jobs"], [])
        self.assertEqual(first_difference(tr, simulate(spec, "fp")), None)
        self.assertEqual(tr["segments"], [dict(start=0,end=4,job=None)])

    def test_uppsala_comparison_and_independent_fp_response(self):
        spec = load_json(ROOT / "examples/uppsala.json")
        a, b = [simulate(spec, p) for p in ("edf", "fp")]
        self.assertEqual(first_difference(a,b), (5,"B#1","A#2"))
        self.assertEqual(a["first_misses"], [])
        self.assertEqual(sum(s["end"]-s["start"] for s in a["segments"] if s["job"]), 34)
        # Critical-instant recurrence for B#1 with one higher priority task.
        response = 4
        while 4 + 2*((response+4)//5) != response:
            response = 4 + 2*((response+4)//5)
        self.assertEqual(response, 8)
        j = next(j for j in b["jobs"] if j["id"] == "B#1")
        self.assertEqual((j["response"],j["miss_remaining"]), (response,1))
        self.assertEqual(account(b,j), (7, {"A#1":2,"B#1":3,"A#2":2}))

    def test_tie_stability_and_absolute_deadlines(self):
        spec = scenario(task("Z",4,15,5,1),task("A",1,15,3,1,2), horizon=6)
        for p in ("edf", "fp"):
            tr = simulate(spec,p)
            reverse = simulate(scenario(*reversed(spec["tasks"]),horizon=6), p)
            self.assertEqual(tr["events"], reverse["events"])
            self.assertEqual(snapshot(tr, 2)[0], "Z#1")
        other = scenario(task("Z",4,15,6,1), task("A",1,15,3,1,2), horizon=6)
        self.assertEqual(snapshot(simulate(other,"edf"), 2)[0], "A#1")
        self.assertEqual(snapshot(simulate(other,"fp"), 2)[0], "Z#1")

    def test_invalid_input(self):
        errors = [scenario(task(),task()), scenario(task(c=0)), scenario(task(d=-3)),
                  scenario(task(p=True)), scenario(task(o=-1)), scenario(task(name="A#1")),
                  scenario(task(t=1), horizon=MAX_JOBS+1), scenario(task(),horizon=False),
                  scenario(task() | {"cost":3}), scenario(), [1]]
        for spec in errors:
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                simulate(spec, "edf")


class EndToEnd(unittest.TestCase):
    def cli(self, *args, ok=True):
        p = subprocess.run([sys.executable, "-B", str(ROOT/"glass.py"), *map(str,args)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0 if ok else 2, p.stderr + p.stdout)
        return p.stdout if ok else p.stderr

    def test_export_replay_and_invalid_records(self):
        spec = ROOT/"examples/uppsala.json"
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "trace.json"
            self.assertIn("First deadline miss at 7",self.cli("run",spec,"--policy","fp","--out",dest))
            self.assertIn("[5,7)  A#2",self.cli("replay",dest,"--from",5,"--to",7))
            self.assertIn("remaining=1",self.cli("at",dest,7))
            self.assertIn("interference A#2  2",self.cli("explain",dest))
            self.assertIn("B#1  0  7  8  8",self.cli("jobs",dest,"--task","B"))
            self.assertIn("EDF B#1   FP A#2",self.cli("compare",spec))
            self.assertIn("time must be",self.cli("at",dest,-1,ok=False))
            self.assertIn("choose",self.cli("replay",dest,"--from",9,"--to",8,ok=False))
            self.assertIn("unknown job",self.cli("explain",dest,"--job","A#9999",ok=False))
            record = load_json(dest)
            record["segments"][0]["start"] = False
            dest.write_text(json.dumps(record))
            self.assertIn("disagrees",self.cli("at",dest,1,ok=False))
            dest.write_text('{"horizon":5,"horizon":4}')
            self.assertIn("duplicate",self.cli("run",dest,"--policy","edf",ok=False))
