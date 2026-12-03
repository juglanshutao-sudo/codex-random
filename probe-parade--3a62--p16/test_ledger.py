import copy
import csv
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from benchmark import measure
from engine import FormatError, Table, Trace
from ledger import Match, contents, read_json
from mix import crossover, recipes, run_profile

ROOT = Path(__file__).resolve().parent
EXAMPLE = ROOT / "examples/crossing.json"
SAVED = ROOT / "examples/after-five.json"


def op(action, key, value=""):
    action = {"p": "put", "d": "del", "g": "get"}[action]
    return {"op": action, "key": key, **({"value": value} if action == "put" else {})}


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "ledger.py"), *map(str, args)],
                          text=True, capture_output=True, check=False)


class Mechanics(unittest.TestCase):
    def test_witness(self):
        m = Match(5)
        for key in (4, 0):
            m.play(op("p", key))
        _, (rh, lp) = m.play(op("p", 9), True)
        self.assertEqual([(e["slot"], e["evicted"]) for e in rh.events if e["action"] == "steal"], [(0, 0)])
        self.assertEqual(lp.writes, 1)
        _, (rh, lp) = m.play(op("d", 4), True)
        moves = lambda tr: [(e["source"], e["slot"]) for e in tr.events if e["action"] == "shift"]
        self.assertEqual(moves(rh), [(0, 4), (1, 0)])
        self.assertEqual(moves(lp), [(1, 4)])
        _, (rh, lp) = m.play(op("g", 14), True)
        self.assertEqual(rh.events[-1], {"action": "early-stop", "slot": 0})
        self.assertEqual((rh.reads, lp.reads), (2, 3))

    def test_full_cycle_duplicate_and_atomic_rejection(self):
        m = Match(4)
        for key in (-1, 3, 7, 11):
            m.play(op("p", key, str(key)))
        before = [t.image() for t in m.tables]
        result, traces = m.play(op("p", 15, "!"), True)
        self.assertEqual(result[0], "full")
        for t in traces:
            self.assertEqual((t.reads, t.writes, t.events[-1]["action"]), (4, 0, "full-circle"))
        self.assertEqual(before, [t.image() for t in m.tables])
        self.assertEqual(m.play(op("p", 11, ""))[0], ("updated", "11"))
        self.assertEqual(m.play(op("g", 11))[0], ("hit", ""))
        m.play(op("d", -1))
        self.assertEqual(m.play(op("g", 11))[0], ("hit", ""))

    def test_every_small_insertion_order_and_deletion(self):
        for n in range(1, 5):
            keys = range(-1, n + 2)
            for size in range(n + 1):
                for order in itertools.permutations(keys, size):
                    for victim in (*order, -7):
                        m = Match(n)
                        expected = {k: str(k) for k in order}
                        for k in order:
                            m.play(op("p", k, str(k)))
                        old = expected.pop(victim, None)
                        self.assertEqual(m.play(op("d", victim))[0],
                                         ("missing" if old is None else "deleted", old))
                        for t in m.tables:
                            self.assertEqual(contents(t), expected)
                            Table.restore(n, t.policy, t.image())
                        for k in keys:
                            self.assertEqual(m.play(op("g", k))[0],
                                             ("hit" if k in expected else "missing", expected.get(k)))

    def test_long_churn_with_reopen(self):
        rng = random.Random(19318)
        for n in (1, 2, 7, 16, 31):
            m = Match(n)
            for i in range(700):
                m.play(op(rng.choice("ppdgg"), rng.randint(-n, n + 2), str(i)))
                m.check_contents()
                if i % 17 == 0:
                    m = Match.reopen(m.snapshot("a"*64))

    def test_dib_may_decrease_inside_a_cluster(self):
        m = Match(6)
        for k in (0, 6, 12, 3):
            m.play(op("p", k))
        img = m.tables[0].image()
        self.assertEqual([r["dib"] for r in img if r], [0, 1, 2, 0])
        self.assertEqual(Table.restore(6, "robin", img).image(), img)

    def test_negative_control(self):
        samples = measure("single-home", 50, 0)
        self.assertEqual(samples["miss", "robin"].reads, {64:128})
        self.assertEqual(samples["miss", "robin"], samples["miss", "linear"])


class Persistence(unittest.TestCase):
    def test_guards(self):
        good = read_json(SAVED)
        for mutation in ("dib", "duplicate", "value", "size", "float", "version", "digest", "disagree"):
            bad = copy.deepcopy(good)
            if mutation == "dib":
                bad["robin"][0]["dib"] += 1
            elif mutation == "duplicate":
                bad["robin"][4] = dict(bad["robin"][0], dib=4)
            elif mutation == "value":
                bad["linear"][0]["value"] = False
            elif mutation == "size":
                bad["linear"].pop()
            elif mutation == "float":
                bad["capacity"] = 5.0
            elif mutation == "version":
                bad["format"] += "x"
            elif mutation == "digest":
                bad["workload_sha256"] = "xyz"
            else:
                bad["robin"][0]["value"] += "!"
            with self.subTest(mutation=mutation), self.assertRaises(FormatError):
                Match.reopen(bad)

    def test_shadowed_and_disconnected_snapshots(self):
        row = lambda k, d: dict(key=k, dib=d, value="")
        with self.assertRaisesRegex(FormatError, "unreachable"):
            Table.restore(4,"robin",[row(0,0),row(1,0),row(4,2),None])
        with self.assertRaisesRegex(FormatError, "unreachable"):
            Table.restore(4,"linear",[row(0,0),None,row(4,2),None])

    def test_cli_reopen_and_checksum(self):
        with tempfile.TemporaryDirectory() as td:
            split, full = Path(td)/"split.json", Path(td)/"full.json"
            self.assertEqual(cli("replay", EXAMPLE, "--resume", SAVED, "--save", split).returncode, 0)
            self.assertEqual(cli("replay", EXAMPLE, "--save", full).returncode, 0)
            self.assertEqual(split.read_bytes(), full.read_bytes())
            self.assertIn("5/5 live", cli("inspect", full).stdout)
            content = read_json(full)
            content["completed"] = 7
            full.write_text(json.dumps(content))
            p = cli("replay", EXAMPLE, "--resume", full)
            self.assertEqual(p.returncode, 2)
            self.assertIn("replayed prefix", p.stderr)
            content["workload_sha256"] = "0" * 64
            full.write_text(json.dumps(content))
            self.assertIn("does not match", cli("replay", EXAMPLE, "--resume", full).stderr)

    def test_bad_workload_no_partial_save(self):
        with tempfile.TemporaryDirectory() as td:
            f, target = Path(td)/"bad.json", Path(td)/"snap"
            target.write_text("retain")
            for bad in ({"capacity":False,"ops":[]}, {"capacity":1,"ops":[op("p", True)]},
                        {"capacity":1,"ops":[dict(op("g", 1), value="extra")]},
                        {"capacity":1,"ops":[{}]}, {"capacity":1,"ops":[[]]}):
                f.write_text(json.dumps(bad))
                result = cli("replay", f, "--save", target)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(target.read_text(), "retain")
            f.write_text('{"capacity":3,"capacity":5,"ops":[]}')
            self.assertIn("duplicate JSON field", cli("replay", f).stderr)

    def test_full_ring_cut_against_all_orders(self):
        for n in range(1, 5):
            for homes in itertools.product(range(n), repeat=n):
                keys = tuple(i*n + home for i, home in enumerate(homes))
                for policy in ("robin", "linear"):
                    reachable = set()
                    for order in itertools.permutations(keys):
                        table = Table(n, policy)
                        for key in order:
                            table.apply(op("p", key), Trace())
                        reachable.add(tuple(row[0] for row in table.slots))
                    for layout in itertools.permutations(keys):
                        image = [dict(key=k, value="", dib=(i-k) % n) for i, k in enumerate(layout)]
                        if layout in reachable:
                            self.assertEqual(Table.restore(n, policy, image).image(), image)
                        else:
                            with self.assertRaises(FormatError):
                                Table.restore(n, policy, image)

    def test_standalone_and_bound_inspection(self):
        bad = ROOT / "examples/forged-cycle.json"
        for tail in ([], ["--workload", ROOT / "examples/full-ring-work.json"]):
            result = cli("inspect", bad, *tail)
            self.assertEqual(result.returncode, 2)
            self.assertIn("full-ring cycle", result.stderr)
        result = cli("inspect", SAVED, "--workload", EXAMPLE)
        self.assertEqual(result.returncode, 0)
        self.assertIn("workload prefix verified", result.stdout)
        with tempfile.TemporaryDirectory() as td:
            doc = read_json(SAVED)
            for policy in ("robin", "linear"):
                doc[policy][0]["value"] = "changed"
            path = Path(td) / "edited.json"
            path.write_text(json.dumps(doc))
            self.assertIn("workload prefix unchecked", cli("inspect", path).stdout)
            r = cli("inspect", path, "--workload", EXAMPLE)
            self.assertEqual(r.returncode, 2)
            self.assertIn("robin slot 0 differs from replayed prefix 5", r.stderr)

    def test_zero_and_out_of_range_steps(self):
        self.assertIn("verified 0/16", cli("replay", EXAMPLE, "--through", 0).stdout)
        self.assertEqual(cli("replay", EXAMPLE, "--step", 0).returncode, 2)
        self.assertEqual(cli("replay", EXAMPLE, "--step", 17).returncode, 2)
        self.assertIn("interval (5, 6]", cli("replay", EXAMPLE, "--resume", SAVED, "--step", 6, "--stats").stdout)


class MixedWorkloads(unittest.TestCase):
    source = ROOT / "examples/mixes.json"

    def test_profile_counts_and_crossover(self):
        data = recipes(self.source)
        expected = {
            "hot-heavy": (100, [220, 160], [0, 0], "none"),
            "miss-heavy": (100, [280, 340], [0, 0], "none"),
            "empty-home": (100, [120, 100], [0, 0], "none"),
            "repair-mix": (120, [360, 400], [80, 40], "1"),
            "same-home": (100, [360, 360], [0, 0], "all"),
        }
        for name, want in expected.items():
            n, reads, writes = run_profile(data, name)
            self.assertEqual((n, reads, writes, crossover(reads, writes)), want)

    def test_raw_drilldown_matches_standard_replay(self):
        def mix(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT / "mix.py"), *map(str,args)],
                                  text=True, capture_output=True)
        with tempfile.TemporaryDirectory() as td:
            csv_path = Path(td) / "rows.csv"
            costs = []
            for price in ("0", "1", "2"):
                result = mix("compare", self.source, "--write-cost", price, "--csv", csv_path)
                self.assertEqual(result.returncode, 0)
                line = next(x for x in result.stdout.splitlines() if x.startswith("repair-mix"))
                costs.append(line.split()[-2])
            self.assertEqual(costs, ["robin","tie","linear"])
            with csv_path.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 520)
            self.assertTrue(all(int(r["workload_step"]) == int(r["measured_step"]) + 3 for r in rows))
            first = next(r for r in rows if r["profile"] == "repair-mix" and r["event"] == "restore-nine")
            self.assertEqual((first["workload_step"],first["robin_writes"],first["linear_writes"]),("9","2","1"))
            case = Path(td) / "work.json"
            case.write_text(mix("emit", self.source, "repair-mix").stdout)
            replay = cli("replay", case, "--step", 9)
            self.assertEqual(replay.returncode, 0)
            detail = mix("explain", self.source, "repair-mix", "restore-nine")
            self.assertEqual(detail.returncode, 0)
            for text in ("    steal        slot=0 key=9 evicted=0", "    place        slot=1 key=9"):
                self.assertIn(text, replay.stdout)
                self.assertIn(text, detail.stdout)
            result = mix("compare", self.source, "--write-cost", "NaN")
            self.assertEqual(result.returncode, 2)
            self.assertIn("write cost", result.stderr)
            result = mix("explain", self.source, "repair-mix", "no-such-event")
            self.assertEqual(result.returncode, 2)
            self.assertIn("absent", result.stderr)


if __name__ == "__main__":
    unittest.main()
