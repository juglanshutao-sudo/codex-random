import contextlib
import copy
import io
import itertools
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from checker import check_case, verify
from model import Invalid, Net, read_json, read_log
from search import align
from trace_align import main


def oracle(raw, trace):
    """Generate all markings with two tokens up front, independently relax the entire graph."""
    places = raw["places"]
    marks = [m for m in itertools.product(range(3), repeat=len(places)) if sum(m) == 2]
    vertices = [(i, m) for i in range(len(trace) + 1) for m in marks]
    edges = []
    for state in vertices:
        i, m = state
        if i < len(trace):
            edges.append((state, (i + 1, m), raw["costs"]["log"]))
        for t in raw["transitions"]:
            old = dict(zip(places, m))
            if not all(old[p] >= w for p, w in t["pre"].items()):
                continue
            for p, w in t["pre"].items():
                old[p] -= w
            for p, w in t["post"].items():
                old[p] += w
            dest = tuple(old.values())
            mode = "tau" if t["label"] is None else "model"
            edges.append((state, (i, dest), raw["costs"][mode]))
            if i < len(trace) and t["label"] == trace[i][1]:
                edges.append((state, (i + 1, dest), raw["costs"]["sync"]))
    dist = {(0, tuple(raw["initial"].get(p, 0) for p in places)): 0}
    for _ in range(len(vertices) - 1):
        changed = False
        for u, v, w in edges:
            if u in dist and (v not in dist or dist[u] + w < dist[v]):
                dist[v] = dist[u] + w
                changed = True
        if not changed:
            break
    return dist.get((len(trace), tuple(raw["final"].get(p, 0) for p in places)))


def random_case(seed):
    rng = random.Random(seed)
    places = ["p", "q", "r"]
    def multiset(n):
        items = rng.choices(places, k=n)
        return {p: items.count(p) for p in set(items)}
    raw = dict(id="random", places=places, initial=multiset(2), final=multiset(2),
               costs={k:rng.randrange(4) for k in ("tau", "model", "log", "sync")}, transitions=[])
    for i in range(rng.randrange(1, 10)):
        w = rng.choice([1, 1, 2])
        raw["transitions"].append(dict(id=str(i), label=rng.choice([None, "A", "B", "A"]),
                                       pre=multiset(w), post=multiset(w)))
    trace = list(enumerate(rng.choices(["A", "B", "C"], k=rng.randrange(6)), 10))
    return raw, trace


class AlignmentTests(unittest.TestCase):
    def setUp(self):
        self.raw = read_json(ROOT / "examples/sequence.json")
        self.net = Net(self.raw)
        self.logs = read_log(ROOT / "examples/cases.csv")
        self.report = read_json(ROOT / "evidence/sequence.json")

    def test_explicit_graph_240_nets(self):
        reached = 0
        for seed in range(240):
            with self.subTest(seed=seed):
                raw, events = random_case(seed)
                goal = oracle(raw, events)
                net = Net(raw)
                item = align(net, "c", events, 1000)
                self.assertEqual(item["status"], "unreachable" if goal is None else "optimal")
                self.assertEqual(item.get("cost"), goal)
                check_case(net, events, item, 1000)
                reached += goal is not None
        self.assertTrue(0 < reached < 240)

    def test_saved_witness(self):
        verify(self.net, self.logs, self.report)
        self.assertEqual([i["cost"] for i in self.report["cases"]], [0,1,1,3])
        for item in self.report["cases"]:
            self.assertEqual(item, align(self.net, item["case"], self.logs[item["case"]], 100000))

    def test_concurrency_silent_loop_and_duplicate_label(self):
        net = Net(read_json(ROOT / "examples/invoice.json"))
        cases = read_log(ROOT / "examples/invoices.csv")
        for case, trace in cases.items():
            item = align(net, case, trace, 300)
            self.assertEqual(item["cost"], 2 if case == "inv-041" else 0)
            ids = [s["transition"] for s in item["steps"]]
            self.assertIn("join", ids)
            self.assertIn("po-auto", ids)
            self.assertNotIn("wait", ids)
            check_case(net, trace, item, 300)

    def test_forged_report(self):
        for field, value in [("event", [True,"A"]), ("transition","release"), ("before",[0,1,1,1]),
                             ("after",[0,0,1,0]), ("cost",False), ("cursor",0.0), ("kind","model")]:
            with self.subTest(field=field):
                altered = copy.deepcopy(self.report)
                altered["cases"][0]["steps"][0][field] = value
                with self.assertRaises(Invalid):
                    verify(self.net, self.logs, altered)
        for field, value in [("steps", []), ("deviations", []), ("lower_bound", []), ("cost", False)]:
            altered = copy.deepcopy(self.report)
            altered["cases"][1][field] = value
            with self.assertRaises(Invalid):
                verify(self.net, self.logs, altered)
        # A feasible alignment can still be suboptimal. Change one sync into log + model.
        changed = copy.deepcopy(self.report["cases"][0])
        old = changed["steps"][0]
        log = dict(old, kind="log", after=old["before"], transition=None, label=None, cost=1)
        model = dict(old, kind="model", event=None, cursor=1, cost=1)
        changed.update(cost=2, deviations=[1, 2], steps=[log, model]+changed["steps"][1:],
                       lower_bound=[[0, list(self.net.initial), 0]])
        with self.assertRaisesRegex(Invalid, "inequality"):
            check_case(self.net, self.logs["complete"], changed, 100000)

    def test_unreachable_and_budget(self):
        self.raw["transitions"][1]["pre"]["review"] = 2
        net = Net(self.raw)
        events = self.logs["missing"]
        result = align(net, "missing", events, 100)
        self.assertEqual(result["status"], "unreachable")
        check_case(net, events, result, 100)
        changed = copy.deepcopy(result)
        changed["closed"].pop()
        changed["states_seen"] -= 1
        changed["states_settled"] -= 1
        with self.assertRaisesRegex(Invalid, "open edge"):
            check_case(net, events, changed, 100)
        small = align(net, "missing", events, 1)
        self.assertEqual(small["status"], "budget")
        self.assertNotIn("cost", small)
        check_case(net, events, small, 1)

    def test_invalid_sources(self):
        for field, value in [("pre", {"review":0}), ("post", {"outside":1}), ("pre",{"review": True}),
                             ("label"," "), ("id","file")]:
            raw = copy.deepcopy(self.raw)
            raw["transitions"][1][field] = value
            with self.assertRaises(Invalid):
                Net(raw)
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.csv"
            for body in ["x,1,F\nx,01,F", "x,,\nx,1,A", "x,1,A\nx,,", "x,0,A", "x,1,", "x,1,A,more"]:
                p.write_text("case,seq,activity\n" + body)
                with self.assertRaises(Invalid):
                    read_log(p)

    def test_cli_roundtrip_exit_and_overwrite(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            model = Path(td) / "net"
            model.write_text(json.dumps(self.raw))
            log = ROOT / "examples/cases.csv"
            result = Path(td) / "result"
            self.assertEqual(main(["align",str(model),str(log),"-o",str(result)]), 0)
            self.assertEqual(main(["verify",str(model),str(log),str(result)]), 0)
            self.assertEqual(main(["align",str(model),str(log),"-o",str(model)]), 2)
            self.assertEqual(json.loads(model.read_text()), self.raw)
            self.assertEqual(main(["align",str(model),str(log),"--max-states","1","-o",str(result)]), 3)
            self.assertEqual(main(["verify",str(model),str(log),str(result)]), 3)


if __name__ == "__main__":
    unittest.main()
