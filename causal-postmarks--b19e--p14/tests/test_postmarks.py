import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from postmarks import Event, Trace, TraceError, parse_event, read_events

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = [str(ROOT / "examples" / f"{p}.jsonl") for p in ("desk", "editor", "press")]


def generated(seed):
    rng = random.Random(seed)
    records, outstanding = [], []
    local_seq = [0] * 4
    for i in range(24):
        p = rng.randrange(4)
        kind = rng.choice(["send", "local", "receive"] if outstanding else ["send", "local"])
        msg = None
        if kind == "send":
            msg = f"m{i}"
            outstanding.append(msg)
        if kind == "receive":
            msg = outstanding.pop(rng.randrange(len(outstanding)))
        local_seq[p] += 1
        records.append(Event(str(i), str(p), local_seq[p], kind, msg))
    for msg in outstanding:
        p = rng.randrange(4)
        local_seq[p] += 1
        records.append(Event("r" + msg, str(p), local_seq[p], "receive", msg))
    rng.shuffle(records)
    return records


class PostmarkTests(unittest.TestCase):
    def test_cut_reports_exact_message_boundaries(self):
        from itertools import product
        seq = [Event("s","A",1,"send","m"),Event("work","A",2,"local"),
               Event("r","B",1,"receive","m"),Event("ack","B",2,"send","n"),
               Event("done","C",1,"receive","n")]
        tr = Trace(seq)
        for a,b,c in product(range(3),range(3),range(2)):
            limits = dict(A=a,B=b,C=c)
            covered = {e.id for e in seq if e.seq<=limits[e.process]}
            ends = [e.id for e in seq if e.seq==limits[e.process]]
            row = tr.cut(ends)
            self.assertEqual(row["events_in_cut"],len(covered))
            self.assertEqual(row["consistent"],not ((b>=1 and a==0) or (c==1 and b<2)))
            self.assertEqual({e["label"] for e in row["sent_not_received"]},
                             {m for send,recv,m in [("s","r","m"),("ack","done","n")]
                              if send in covered and recv not in covered})
        with self.assertRaises(TraceError):
            tr.cut(["s","work"])

    def test_audit_catches_reverse_misclassification(self):
        from unittest.mock import patch
        from postmarks import relation
        tr = Trace([Event("s","A",1,"send","m"), Event("r","B",1,"receive","m")])
        def broken(a,b):
            answer = relation(a,b)
            return "concurrent" if answer == "after" else answer
        with patch("postmarks.relation", broken), self.assertRaises(TraceError) as error:
            tr.audit()
        self.assertEqual(error.exception.report["reachability_relation"], "after")

    def setUp(self):
        self.trace = Trace(read_events(SAMPLE))

    def test_three_process_clock_and_witness(self):
        t = self.trace
        self.assertEqual(t.processes, ["desk", "editor", "press"])
        self.assertEqual(t.clocks["ok"], [3, 3, 3])
        result = t.compare("approve", "pitch")
        self.assertEqual(result["relation"], "after")
        path = result["chain"]
        self.assertEqual([e["start"] for e in path], ["pitch", "read", "ink", "proof"])
        self.assertEqual(path[-1]["end"], "approve")
        self.assertEqual(t.compare("pitch", "pitch")["relation"], "same")
        self.assertEqual(set(t.concurrent("edit")["concurrent_with"]),
                         {"plates", "read", "ink", "coffee", "proof", "approve"})
        self.assertEqual(t.compare("edit", "read")["opposing_components"], [
            {"process": "editor", "left": 2, "right": 1}, {"process": "press", "left": 0, "right": 2}])

    def test_directed_cycle_is_closed_and_has_no_tail(self):
        rows = list(read_events([str(ROOT / "examples/cycle.jsonl")]))
        rows.append(Event("0tail", "A", 3, "local"))
        with self.assertRaises(TraceError) as cm:
            Trace(rows)
        ring = cm.exception.report["cycle"]
        self.assertEqual({e["start"] for e in ring}, {"as", "bs", "ar", "br"})
        for i, edge in enumerate(ring):
            self.assertEqual(edge["end"], ring[(i+1) % len(ring)]["start"])

    def test_invalid_evidence(self):
        s = Event("a", "A", 1, "send", "x")
        for events, code in [
            ([], "empty"), ([s, s], "duplicate_event"), ([s], "unmatched"),
            ([s, Event("b", "B", 1, "send", "x")], "duplicate_endpoint"),
            ([s, Event("b", "A", 1, "receive", "x")], "bad_sequence"),
            ([Event("r", "B", 3, "receive", "x")], "bad_sequence"),
        ]:
            with self.subTest(code=code), self.assertRaises(TraceError) as cm:
                Trace(events)
            self.assertEqual(cm.exception.report["error"], code)
        with self.assertRaises(TraceError):
            self.trace.compare("absent", "pitch")
        for seq in (True, 1.0, 0):
            with self.assertRaises(ValueError):
                parse_event(dict(id="i", process="p", seq=seq, kind="local"))

    def test_shuffled_rows_and_self_message(self):
        rows = list(read_events(SAMPLE))
        self.assertEqual(self.trace.report(), Trace(reversed(rows)).report())
        trace = Trace([Event("s", "A", 1, "send", "m"), Event("r", "A", 2, "receive", "m")])
        self.assertEqual(trace.clocks["r"], [2])
        self.assertEqual(len(trace.report()["edges"]), 2)
        self.assertEqual(trace.audit()["ordered_pairs"], 4)

    def test_minimal_and_parallel(self):
        trace = Trace([Event("a", "A", 1, "local"), Event("b", "B", 1, "local")])
        self.assertEqual(trace.audit()["relations"], {"same": 2, "concurrent": 2})

    def test_random_reachability_and_certificate_replay(self):
        for seed in range(48):
            trace = Trace(generated(seed))
            self.assertEqual(trace.audit()["ordered_pairs"], len(trace.events) ** 2)
            for a in trace.events:
                b = trace.order[(seed + int(trace.events[a].seq)) % len(trace.order)]
                result = trace.compare(a, b)
                if "chain" in result:
                    origin, end = (a, b) if result["relation"] == "before" else (b, a)
                    for edge in result["chain"]:
                        first, second = trace.events[edge["start"]], trace.events[edge["end"]]
                        self.assertEqual(first.id, origin)
                        if edge["kind"] == "local":
                            self.assertEqual((first.process, first.seq+1), (second.process, second.seq))
                        else:
                            self.assertEqual((first.kind, second.kind), ("send", "receive"))
                            self.assertEqual(first.message, second.message)
                        origin = second.id
                    self.assertEqual(origin, end)
                elif result["relation"] == "concurrent":
                    x, y = result["opposing_components"]
                    self.assertGreater(x["left"], x["right"])
                    self.assertLess(y["left"], y["right"])

    def test_cli(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT/"postmarks.py"), *args],
                                  text=True, capture_output=True)
        result = run("clocks", *SAMPLE)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), self.trace.report())
        for fixture, code in [("open", "unmatched"), ("cycle", "cycle")]:
            result = run("audit", str(ROOT / f"examples/{fixture}.jsonl"))
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stderr)["error"], code)
            self.assertEqual(result.stdout, "")
        result = run("clocks", str(ROOT/"examples/missing-file"))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stderr)["error"], "io")


if __name__ == "__main__":
    unittest.main()
