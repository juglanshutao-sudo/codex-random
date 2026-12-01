"""Use all integer endpoint pairs and enumerate each released job independently."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from demand import FiniteDemand, interval
from engine import load_json, simulate
from tick_model import run as paper_grid


def workload(spec, cut):
    jobs = []
    for r in range(cut):
        for t in spec["tasks"]:
            shift = r - t.get("offset", 0)
            if shift >= 0 and shift % t["period"] == 0:
                jobs.append((r, r+t["deadline"], t["id"], t["execution"]))
    return jobs


def exhaustive(jobs, cut, costs=None):
    costs = costs or {}
    for b in range(1, cut+1):
        candidates = []
        for a in range(b):
            charge = sum(costs.get(n,c) for r,d,n,c in jobs if r >= a and d <= b)
            if charge > b-a:
                candidates.append((charge-b+a, a))
        if candidates:
            excess, start = max(candidates)
            return (start,b,excess)
    return None


def key(report):
    return (report["start"], report["end"], report["excess"]) if report is not None else None


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT/"glass.py"), *map(str,args)],
                          capture_output=True, text=True)


class DemandAnalysis(unittest.TestCase):
    def test_all_interval_pairs_and_all_budget_values(self):
        rng = random.Random(14821)
        for case in range(180):
            h = rng.randint(1,13)
            tasks = [dict(id=chr(65+i), period=rng.randint(1,8), deadline=rng.randint(1,10),
                          execution=rng.randint(1,7), priority=i, offset=rng.randint(0,6))
                     for i in range(rng.randint(1,4))]
            spec = dict(horizon=h, tasks=tasks)
            cut = rng.randint(0,h)
            jobs = workload(spec, cut)
            calc = FiniteDemand(spec, cut)
            with self.subTest(case=case):
                expected = exhaustive(jobs,cut)
                self.assertEqual(key(calc.first()), expected)
                if cut:
                    observed = paper_grid(dict(spec, horizon=cut), "edf")[2]
                    observed_first = min((point[0] for point in observed.values()), default=None)
                    self.assertEqual(observed_first, expected[1] if expected else None)
                for b in range(1,cut+1):
                    for a in range(b):
                        direct = Counter()
                        for r,d,n,c in jobs:
                            if a <= r and d <= b:
                                direct[n] += c
                        report = interval(spec, a, b)
                        self.assertEqual({r["task"]:r["demand"] for r in report["rows"]}, dict(direct))
                for t in tasks:
                    n = t["id"]
                    result = calc.budget(n)
                    if exhaustive(jobs,cut,{n:0}):
                        self.assertEqual(result["status"], "other_overload")
                        self.assertEqual(key(result["witness"]), exhaustive(jobs,cut,{n:0}))
                    elif not any(j[2]==n and j[1]<=cut for j in jobs):
                        self.assertEqual(result["status"], "no_deadline")
                    else:
                        passing = [c for c in range(t["deadline"]+2) if not exhaustive(jobs,cut,{n:c})]
                        self.assertEqual(result["limit"], max(passing))
                        self.assertEqual(key(result["witness"]), exhaustive(jobs,cut,{n:max(passing)+1}))

    def test_latest_start_for_equal_excess_and_horizon_cut(self):
        spec = dict(horizon=5, tasks=[
            dict(id="early",period=9,execution=2,deadline=5,priority=0),
            dict(id="late",period=9,execution=4,deadline=3,priority=0,offset=2)])
        self.assertIsNone(FiniteDemand(spec,4).first())
        self.assertEqual(key(FiniteDemand(spec).first()), (2,5,1))
        self.assertEqual(interval(spec,0,5)["excess"],1)

    def test_offset_review_workload_repeats_external_predictions(self):
        spec = load_json(ROOT/"examples/review-offsets.json")
        self.assertIsNone(FiniteDemand(spec,4).first())
        self.assertEqual(key(FiniteDemand(spec).first()), (0,5,2))
        for pol, victim, due, remaining in (("edf","A#1",5,2), ("fp","α#1",4,2)):
            cpu, jobs, misses = paper_grid(spec,pol)
            tr = simulate(spec,pol)
            self.assertEqual(len(jobs),9)
            self.assertTrue(all("OUT" not in name for name in jobs))
            self.assertEqual(tr["first_misses"],[dict(t=due,kind="miss",job=victim,remaining=remaining)])
            self.assertEqual(cpu,[s["job"] for s in tr["segments"] for _ in range(s["end"]-s["start"])])
            self.assertEqual(misses[victim],(due,remaining))
        self.assertEqual(paper_grid(spec,"fp")[0][1:4],["A#1","A#1","B#1"])

    def test_no_positive_budget_and_simultaneous_audit_selection(self):
        spec = dict(horizon=2,tasks=[
            dict(id="A",period=5,execution=3,deadline=2,priority=1),
            dict(id="B",period=5,execution=2,deadline=2,priority=1)])
        result = FiniteDemand(spec).budget("A")
        self.assertEqual(result["limit"],0)
        self.assertEqual(key(result["witness"]), (0,2,1))
        with tempfile.TemporaryDirectory() as folder:
            scenario = Path(folder)/"simultaneous.json"
            trace = Path(folder)/"trace.json"
            scenario.write_text(json.dumps(spec))
            self.assertEqual(cli("run",scenario,"--policy","edf","--out",trace).returncode,0)
            report = cli("audit",trace,"--job","B#1")
            self.assertEqual(report.returncode,0,report.stderr)
            self.assertIn("cohort: A#1, B#1",report.stdout)
            self.assertIn("task ID: A < B",report.stdout)

    def test_scaled_course_question_and_independent_grid(self):
        spec = load_json(ROOT/"examples/dresden-thirds.json")
        result = FiniteDemand(spec).budget("T3")
        self.assertEqual(result["limit"],4)
        chosen = spec["tasks"][2]
        chosen["execution"] = 4
        self.assertFalse(paper_grid(spec,"edf")[2])
        chosen["execution"] = 5
        self.assertTrue(paper_grid(spec,"edf")[2])
        self.assertEqual(key(result["witness"]), key(FiniteDemand(spec).first()))

    def test_sweep_at_job_cap(self):
        spec = dict(horizon=20000,tasks=[dict(id="A",period=1,execution=1,deadline=1,priority=0)])
        calc = FiniteDemand(spec)
        self.assertEqual(len(calc.jobs),20000)
        self.assertIsNone(calc.first())
        self.assertEqual(key(calc.first({"A":2})),(0,1,1))

    def test_cli_certificates_and_invalid_queries(self):
        spec = ROOT/"examples/review-offsets.json"
        def check(code, expected, *args):
            run = cli(*args)
            self.assertEqual(run.returncode, code, run.stderr)
            self.assertIn(expected, run.stdout + run.stderr)
        trace = ROOT/"evidence/review-fp-h13.json"
        check(0,"Window 3 = self 0 + other jobs 3","audit",trace)
        check(0,"owed at 4=0  finish=3","audit",trace,"--job","α#1")
        check(2,"choose a first-miss job","audit",trace,"--job","A#1")
        check(0,"demand 7   capacity 5","pressure",spec)
        check(0,"No interval with excess", "pressure",spec,"--through",4)
        check(0,"Spare capacity","pressure",spec,"--interval",1,4)
        check(2,"exceeds --through","pressure",spec,"--interval",2,5,"--through",3)
        check(2,"interval must satisfy","pressure",spec,"--interval",5,5)
        check(2,"through must be","pressure",spec,"--through",-1)
        check(2,"unknown task","budget",spec,"--task","bogus")
        check(0,"Other work already exceeds", "budget",spec,"--task","OUT")
        check(0,"no finite upper bound", "budget",spec,"--task","OUT","--through",1)
        check(0,"cost 5", "budget",ROOT/"examples/dresden-thirds.json","--task","T3")

    def test_create_only_race_and_preserved_files(self):
        spec = ROOT/"examples/uppsala.json"
        with tempfile.TemporaryDirectory() as folder:
            original = Path(folder)/"scenario.json"
            original.write_bytes(spec.read_bytes())
            trace = Path(folder)/"trace.json"
            def write(policy):
                return cli("run",original,"--policy",policy,"--out",trace)
            with ThreadPoolExecutor(2) as pool:
                runs = list(pool.map(write,["edf","fp"]))
            self.assertEqual(sorted(p.returncode for p in runs),[0,2])
            self.assertIn("already exists", next(p.stderr for p in runs if p.returncode))
            self.assertEqual(cli("at",trace,0).returncode,0)
            saved = trace.read_bytes()
            self.assertEqual(write("fp").returncode,2)
            self.assertEqual(trace.read_bytes(),saved)
            self.assertEqual(cli("run",original,"--policy","fp","--out",trace,"--replace").returncode,0)
            self.assertEqual(json.loads(trace.read_text())["policy"],"fp")
            self.assertEqual(cli("run",original,"--policy","edf","--out",original,"--replace").returncode,2)
            self.assertEqual(original.read_bytes(),spec.read_bytes())
