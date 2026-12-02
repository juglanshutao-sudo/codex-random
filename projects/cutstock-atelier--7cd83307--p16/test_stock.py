import copy
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from certificate import make_certificate, verify
from stock import Board, homogeneous_capacity, load_json, read_job, search

ROOT = Path(__file__).resolve().parent


def job_data(lengths, parts, kerf):
    return {"unit": "mm", "kerf": kerf,
            "stock": [dict(id=f"B{i}", length=n, left_trim=0, right_trim=0) for i,n in enumerate(lengths)],
            "parts": [dict(id=f"P{i}", length=n, count=q) for i,(n,q) in enumerate(parts)]}


def solution(data, budget=100000):
    job = read_job(data)
    cert = make_certificate(job, *search(job, budget))
    verify(job, cert)
    return job, cert


def oracle(job):
    """Assign every labeled part to a physical board; check occupied lengths in aggregate."""
    pieces = [length for _, length, qty in job.parts for _ in range(qty)]
    best = None
    for assignment in itertools.product(range(len(job.boards)), repeat=len(pieces)):
        groups = {}
        for p, b in zip(pieces, assignment):
            groups.setdefault(b, []).append(p)
        for b, row in groups.items():
            gap = job.boards[b].usable - sum(row) - (len(row)-1)*job.kerf
            if gap != 0 and gap < job.kerf:
                break
        else:
            score = sum(job.boards[b].length for b in groups), len(groups)
            best = score if best is None else min(score, best)
    return best


class Planner(unittest.TestCase):
    def test_seeded_against_independent_labeled_assignment(self):
        rng = random.Random(61073)
        for trial in range(220):
            data = job_data([rng.randint(3, 19) for _ in range(rng.randrange(5))],
                            [(rng.randint(1, 9), rng.randint(1, 2)) for _ in range(rng.randrange(4))], rng.randrange(4))
            for board in data["stock"]:
                if rng.random() < .3 and board["length"] >= max(data["kerf"], 1):
                    board["left_trim"] = rng.randint(max(data["kerf"], 1), board["length"])
            job, cert = solution(data)
            want = oracle(job)
            with self.subTest(trial=trial, data=data):
                self.assertEqual(cert["search"]["status"], "optimal" if want is not None else "infeasible")
                actual = cert["totals"]
                self.assertEqual(None if actual is None else (actual["drawn"], actual["boards"]), want)

    def test_end_sliver_and_final_blade_width(self):
        for n, result, cuts in ((103, "optimal", 1), (104, "infeasible", None),
                                (105, "infeasible", None), (106, "optimal", 2), (107, "optimal", 2)):
            _, cert = solution(job_data([n], [(50,2)], 3))
            self.assertEqual(cert["search"]["status"], result)
            if cuts:
                self.assertEqual(cert["totals"]["passes"], cuts)

    def test_repeated_dimensions_separate_demand_names(self):
        _, cert = solution(job_data([103], [(50,1),(50,1)], 3))
        self.assertEqual({c["part"] for c in cert["boards"][0]["cuts"]}, {"P0","P1"})

    def test_budget_outcomes_and_limits(self):
        for n, status in ((103,"feasible"), (104,"unknown")):
            job, cert = solution(job_data([n], [(50,2)], 3), 0)
            self.assertEqual(cert["search"]["status"], status)
            self.assertEqual(cert["search"]["work"], 0)
        job, cert = solution(job_data([103], [(50,2)], 3))
        with self.assertRaisesRegex(ValueError, "replay limit"):
            verify(job, cert, replay_limit=1)
        self.assertEqual(solution(job_data([], [], 0), 0)[1]["totals"]["boards"], 0)

    def test_tampered_certificate(self):
        job, cert = solution(job_data([103], [(50,2)], 3))
        changes = [
            lambda c: c["boards"].extend(c["boards"][:1]),
            lambda c: c["boards"][0].update(id="invented"),
            lambda c: c["boards"][0]["cuts"][1].update(end=102),
            lambda c: c["boards"][0]["cuts"][0].update(start=False),
            lambda c: c["boards"][0]["cuts"][0].update(separation="stock_end"),
            lambda c: c["boards"][0]["cuts"].pop(),
            lambda c: c["boards"][0].update(remainder=True),
            lambda c: c["totals"].update(sawdust=11),
            lambda c: c["search"].update(work=0),
            lambda c: c.update(job_sha256="wrong"),
            lambda c: c.update(boards=None),
            lambda c: c.update(totals=None, boards=None, search=dict(c["search"],status="infeasible"))]
        for mutate in changes:
            broken = copy.deepcopy(cert)
            mutate(broken)
            with self.assertRaises(ValueError):
                verify(job, broken)

    def test_limits_and_invalid_input(self):
        for mutate in (lambda d: d.update(extra=2), lambda d: d.update(kerf=False),
                       lambda d: d["stock"][0].update(left_trim=2),
                       lambda d: d["stock"].append(d["stock"][0]),
                       lambda d: d["parts"][0].update(count=0), lambda d: d["parts"][0].update(id=["wrong"])):
            data = job_data([10],[(1,1)],3)
            mutate(data)
            with self.assertRaises(ValueError):
                read_job(data)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            load_json('{"stock":[],"stock":[]}')

    def test_cli_saved_export_and_wrong_order(self):
        def cli(*args):
            return subprocess.run([sys.executable, str(ROOT/"ledger.py"), *args], capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as out:
            job = ROOT/"examples/window-frame.json"
            result = cli("plan", job)
            self.assertEqual(result.returncode, 0)
            path = Path(out)/"plan.json"
            path.write_text(result.stdout)
            self.assertEqual(cli("verify", job, path).returncode, 0)
            sheet = cli("sheet", job, path)
            self.assertIn("Drawn 3593 = finished 3500", sheet.stdout)
            wrong = cli("verify", ROOT/"examples/end-match.json", path)
            self.assertEqual(wrong.returncode, 2)
            self.assertIn("fingerprint", wrong.stderr)
            data = json.loads(result.stdout)
            data["search"] = None
            path.write_text(json.dumps(data))
            self.assertNotIn("Traceback", cli("verify", job, path).stderr)

class Revision(unittest.TestCase):
    def test_archived_v1_certificate_replays(self):
        data = load_json((ROOT/"examples/window-frame.json").read_text())
        cert = load_json((ROOT/"evidence/v1/frame-plan.json").read_text())
        self.assertEqual(verify(read_job(data), cert), "optimal")

    def test_equivalent_boards_can_have_different_trim_origins(self):
        data = job_data([105,105,100], [(48,2)], 3)
        data["stock"][0]["left_trim"] = 5
        data["stock"][1]["right_trim"] = 5
        job, cert = solution(data)
        self.assertEqual((cert["totals"]["drawn"], cert["totals"]["boards"]), oracle(job))
        self.assertEqual(len(set(b["id"] for b in cert["boards"])), 2)
        for b in cert["boards"]:
            self.assertEqual(b["cuts"][0]["start"], b["left_trim"])

    def test_archived_v2_certificate_replays(self):
        job = read_job(load_json((ROOT/"examples/window-frame.json").read_text()))
        cert = load_json((ROOT/"evidence/v2/frame-plan.json").read_text())
        self.assertEqual(verify(job, cert), "optimal")

    def test_homogeneous_slots_upper_bound_for_mixed_parts(self):
        # Removing other sizes can only free space for a full final pass.
        for usable, kerf in itertools.product(range(1, 15), range(4)):
            board = Board("A", usable, 0, 0)
            for count in range(1, 5):
                for sizes in itertools.combinations_with_replacement(range(1, 6), count):
                    gap = usable - sum(sizes) - (count - 1)*kerf
                    if gap == 0 or gap >= kerf:
                        for size in set(sizes):
                            self.assertLessEqual(sizes.count(size), homogeneous_capacity(board, size, kerf))

    def test_cover_bound_preserves_exact_mixed_fill(self):
        # A 48 and a 49 fit although two 48s cannot leave a full last kerf.
        data = job_data([100], [(48,1),(49,1)], 3)
        job, cert = solution(data)
        self.assertEqual(cert["search"]["status"], "optimal")
        self.assertEqual(oracle(job), (100,1))

    def test_capacity_bound_on_review_cases(self):
        from studies.benchmarks import cases
        for name, expected in (("equal-stock", (1000,10)), ("near-end-shortage", None),
                               ("equal-usable-different-raw", (1008,10))):
            job, cert = solution(cases()[name])
            self.assertEqual(cert["search"]["work"], 1)
            self.assertEqual(cert["search"]["status"], "optimal" if expected else "infeasible")
            if expected:
                self.assertEqual((cert["totals"]["drawn"], cert["totals"]["boards"]), expected)

    def test_tiny_mixed_inventories_against_oracle(self):
        rng = random.Random(39127)
        for trial in range(400):
            kerf = rng.randrange(4)
            choices = []
            for _ in range(rng.randint(1,3)):
                usable = rng.randint(2,13)
                left = rng.choice((0,kerf,kerf+1))
                right = rng.choice((0,kerf,kerf+1))
                choices.append((usable + left + right,left,right))
            boards = rng.choices(choices,k=rng.randint(1,4))
            data = job_data([b[0] for b in boards],
                            [(rng.randint(1,7), rng.randint(1,2)) for _ in range(rng.randint(1,3))], kerf)
            for row, (_,left,right) in zip(data["stock"],boards):
                row.update(left_trim=left,right_trim=right)
            job, cert = solution(data)
            want = oracle(job)
            totals = cert["totals"]
            self.assertEqual(None if totals is None else (totals["drawn"], totals["boards"]), want,
                             msg=f"seed 39127 trial {trial}: {data}")
            self.assertEqual(cert["search"]["status"], "optimal" if want else "infeasible")


if __name__ == "__main__":
    unittest.main()
