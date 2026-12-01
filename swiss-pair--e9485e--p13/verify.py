"""Compare the production optimizer with an independent permutation oracle and exercise the public CLI."""
import copy
from functools import cache
from itertools import permutations
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

import swiss

ROOT = Path(__file__).resolve().parent


@cache
def layouts(n):
    # Place participants on consecutive boards in every possible order. Erase
    # board order and player orientation; the final fake ID can receive a bye.
    n += n % 2
    found = set()
    for sequence in permutations(range(n)):
        boards = zip(sequence[::2], sequence[1::2])
        found.add(tuple(sorted(tuple(sorted(board)) for board in boards)))
    return sorted(found)


def oracle(event, absent, forced=None):
    active = [p for p in event["players"] if p not in absent]
    points = dict.fromkeys(event["players"], 0)
    meetings, byes = [], []
    for r in event["rounds"]:
        if r["bye"] is not None:
            byes.append(r["bye"])
            points[r["bye"]] += 2
        for a, b, result in r["games"]:
            meetings.append(frozenset([a, b]))
            points[a] += {"draw": 1, "1-0": 2, "0-1": 0}[result]
            points[b] += {"draw": 1, "1-0": 0, "0-1": 2}[result]
    evaluations = []
    for arrangement in layouts(len(active)):
        if forced is not None and forced not in arrangement:
            continue
        bye = None
        previous, gaps = [], []
        for a, b in arrangement:
            if b == len(active):
                bye = active[a]
            else:
                a, b = active[a], active[b]
                previous.append(meetings.count(frozenset([a, b])))
                gaps.append(abs(points[a] - points[b]))
        objective = (sum(v > 0 for v in previous), byes.count(bye),
                     sum(previous), points.get(bye, 0), sum(gaps))
        evaluations.append((objective, arrangement))
    best, chosen = min(evaluations)
    count = sum(obj == best for obj, _ in evaluations)
    return best, count, chosen, points


def random_event(rng, n):
    names = [f"ID-{i}" for i in reversed(range(n))]
    event = {"rules": "club-swiss/1", "players": names, "rounds": []}
    for _ in range(rng.randrange(8)):
        present = rng.sample(names, rng.randrange(2, n+1))
        absent = [x for x in names if x not in present]
        bye = present.pop() if len(present) % 2 else None
        games = [[a, b, rng.choice(["draw", "0-1", "1-0"])] for a, b in zip(present[::2], present[1::2])]
        event["rounds"].append({"games": games, "absent": absent, "bye": bye})
    return event


def cli(*args, code=0):
    p = subprocess.run([sys.executable, str(ROOT / "swiss.py"), *map(str, args)],
                       capture_output=True, text=True)
    if p.returncode != code:
        raise AssertionError((args, p.stderr, p.returncode, code))
    if code == 2:
        assert p.stderr.startswith("swiss: ") and "Traceback" not in p.stderr
        return p.stderr
    return json.loads(p.stdout)


def load(name):
    return json.loads((ROOT / name).read_text())


class Checks(unittest.TestCase):
    def test_permutation_oracle(self):
        rng = random.Random(85713)
        for n in range(2, 9):
            for _ in range(30):
                event = random_event(rng, n)
                absent = rng.sample(event["players"], rng.randrange(n-1))
                active = [p for p in event["players"] if p not in absent]
                expected, count, matching, points = oracle(event, absent)
                card = swiss.card(event, absent, relax=True)
                pairs = [tuple(active.index(p) for p in b["players"]) for b in card["boards"]]
                if card["bye"] is not None:
                    pairs.append((active.index(card["bye"]), len(active)))
                self.assertEqual(sorted(pairs), list(matching))
                self.assertEqual(tuple(card["cost"].values()), expected)
                self.assertEqual(card["equally_optimal"], count)
                self.assertEqual(swiss.restore(event).score, points)
                self.assertEqual(card["status"] == "strict", expected[:2] == (0, 0))

    def test_full_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            path = ROOT / "examples/club.json"
            result = cli("next", path)
            self.assertEqual(result, load("evidence/club-round4.json"))
            updated = cli("record", path, ROOT / "examples/club-round4-filled.json")
            self.assertEqual(updated, load("evidence/club-after4.json"))
            next_event = p / "updated.json"
            next_event.write_text(json.dumps(updated))
            self.assertEqual(cli("replay", next_event), load("evidence/club-replay.json"))
            self.assertIn("stale", cli("record", next_event, ROOT / "examples/club-round4-filled.json", code=2))
            blocked = cli("next", ROOT / "examples/exhausted.json", code=3)
            self.assertEqual(blocked, load("evidence/blocked.json"))
            self.assertEqual(blocked["cost"]["rematch_boards"], 1)
            self.assertEqual(blocked["bye_history"], [3])
            relaxed = cli("next", ROOT / "examples/exhausted.json", "--relax")
            relaxed["boards"][0]["result"] = "draw"
            filled = p / "relaxed.json"
            filled.write_text(json.dumps(relaxed))
            self.assertIn("--relax", cli("record", ROOT / "examples/exhausted.json", filled, code=2))
            ledger = cli("record", ROOT / "examples/exhausted.json", filled, "--relax")
            self.assertEqual(ledger["rounds"][-1]["issued_under"], "relaxed")
            altered = load("examples/club-round4-filled.json")
            altered["boards"][0]["players"].reverse()
            filled.write_text(json.dumps(altered))
            self.assertIn("differs", cli("record", path, filled, code=2))
            absent = cli("next", path, "--absent", "G")
            self.assertIsNone(absent["bye"])
            self.assertEqual(len(absent["boards"]), 3)

    def test_validation(self):
        template = load("examples/club.json")
        changes = [
            ("bye", None), ("bye", "H"), ("games", [["A", "B", "draw"]]),
            ("games", [["A", "B", "draw"], ["A", "C", "draw"], ["D", "E", "draw"]]),
            ("games", [["A", "A", "draw"]]), ("games", [["A", "B", "win"]]),
            ("games", [["A", "X", "draw"]]), ("games", [["A", "G", "draw"]]),
            ("absent", ["H"]), ("absent", ["A", "A"]), ("games", []),
        ]
        for key, value in changes:
            event = copy.deepcopy(template)
            event["rounds"][0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                swiss.restore(event)
        for bad in (["A", "A"], list(map(str, range(19))), [" A", "B"], ["A"]):
            with self.assertRaises(ValueError):
                swiss.restore({"rules": "club-swiss/1", "players": bad, "rounds": []})
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "malformed.json"
            p.write_text('{"rules":"club-swiss/1","players":["A","B"],"rounds":[],"rounds":[]}')
            self.assertIn("duplicate key", cli("replay", p, code=2))

    def test_competing_allocations(self):
        rng = random.Random(91832)
        cases = 0
        for n in range(2, 9):
            for _ in range(12):
                event = random_event(rng, n)
                absent = rng.sample(event["players"], rng.randrange(n-1))
                active = [p for p in event["players"] if p not in absent]
                target = rng.choice(active)
                report = swiss.explain(event, target, absent)
                best = tuple(report["optimal_cost"].values())
                self.assertEqual(len(report["options"]), len(active)-1 + len(active)%2)
                count = 0
                for opt in report["options"]:
                    partner = opt["partner"]
                    j = len(active) if partner is None else active.index(partner)
                    forced = tuple(sorted((active.index(target), j)))
                    expected, ways, chosen, _ = oracle(event, absent, forced)
                    self.assertEqual(tuple(opt["best_cost"].values()), expected)
                    self.assertEqual(opt["optimal_count_with_choice"], ways)
                    boards = [tuple(active.index(x) for x in edge) for edge in opt["witness"]["boards"]]
                    bye = opt["witness"]["bye"]
                    if bye is not None:
                        boards.append((active.index(bye), len(active)))
                    self.assertEqual(sorted(boards), list(chosen))
                    first = next((i for i, (x,y) in enumerate(zip(best, expected)) if x != y), None)
                    if first is None:
                        count += ways
                        self.assertIsNone(opt["first_worse"])
                    else:
                        self.assertEqual(opt["first_worse"]["criterion"], swiss.FIELDS[first])
                        self.assertGreater(opt["first_worse"]["forced"], opt["first_worse"]["global"])
                    cases += 1
                self.assertEqual(count, report["global_optimal_count"])
        self.assertEqual(cases, 278)
        result = cli("explain", ROOT / "examples/club.json", "E")
        self.assertEqual(result, load("evidence/why-e.json"))
        printed = subprocess.check_output([sys.executable, ROOT / "swiss.py", "explain",
                                           ROOT / "examples/club.json", "E", "--text"], text=True)
        self.assertEqual(printed, (ROOT / "evidence/why-e.txt").read_text())
        self.assertIn("轮空者既往轮空数 0 → 1", printed)
        forced_bye = next(o for o in result["options"] if o["partner"] is None)
        self.assertEqual(forced_bye["first_worse"]["criterion"], "bye_previous_count")
        self.assertIn("present", cli("explain", ROOT / "examples/club.json", "G", "--absent", "G", code=2))

    def test_issued_rounds(self):
        e = {"rules": "club-swiss/1", "players": ["青", "金"], "rounds": []}
        base = {"absent": [], "bye": None, "games": [["青", "金", "draw"]]}
        e["rounds"] = [{**base, "issued_under": "strict"}, dict(base)]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.json"

            def save(value):
                e["rounds"][1]["issued_under"] = value
                path.write_text(json.dumps(e))

            path.write_text(json.dumps(e))
            self.assertEqual(cli("replay", path)["rounds"][1]["issued_under"], "imported")
            save("relaxed")
            self.assertEqual(cli("replay", path)["rounds"][1]["issued_under"], "relaxed")
            for claimed in ("strict", {}, None, "bogus"):
                save(claimed)
                for command in ("next", "replay"):
                    self.assertIn("round 2:", cli(command, path, code=2))
            # Three equally good opening matchings. The engine issues just one.
            tied = {"rules": "club-swiss/1", "players": list("ABCD"), "rounds": [
                {"absent": [], "bye": None, "games": [["A","C","draw"],["B","D","draw"]],
                 "issued_under": "strict"}]}
            path.write_text(json.dumps(tied))
            self.assertIn("issued pairing", cli("replay", path, code=2))
            del tied["rounds"][0]["issued_under"]
            path.write_text(json.dumps(tied))
            self.assertTrue(cli("replay", path)["rounds"][0]["matches_optimal_cost"])
            tied["rounds"][0].update(games=[["D","C","draw"],["B","A","draw"]], issued_under="strict")
            path.write_text(json.dumps(tied))
            self.assertEqual(cli("replay", path)["rounds"][0]["issued_under"], "strict")

    def test_public_tournament(self):
        report = cli("replay", ROOT / "examples/public-practice.json")
        self.assertEqual(report, load("evidence/public-replay.json"))
        expected = [3, .5, 2, 2.5, 1, 1.5, 1.5, 2, 3, 3]
        self.assertEqual({r["id"]: r["points"] for r in report["standings"]},
                         {f"P{i:02}": pts for i, pts in enumerate(expected, 1)})
        self.assertEqual(sum(len(r["boards"]) for r in report["rounds"]), 20)
        self.assertTrue(all(r["cost"]["rematch_boards"] == 0 for r in report["rounds"]))

    def test_v0_and_size_limit(self):
        output = subprocess.check_output([sys.executable, ROOT / "docs/v0_probe.py"], text=True)
        self.assertEqual(output, (ROOT / "evidence/v0.txt").read_text())
        plan = cli("next", ROOT / "examples/greedy-trap.json")
        self.assertEqual(plan["equally_optimal"], 4)
        for n in (17, 18):
            names = [str(i) for i in range(n)]
            c = swiss.card({"rules": "club-swiss/1", "players": names, "rounds": []}, [], False)
            self.assertEqual(c["equally_optimal"], 34459425)
            self.assertEqual(len(c["boards"]), n // 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
