"""Bounded exhaustive check, long clocks and mutation witnesses for Gray Ferry."""
import argparse
import importlib.util
import itertools
import json
import random
import sys
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory

from ferry import Event, State, Violation, audit, parse, run, step

HERE = Path(__file__).resolve().parent


def all_inputs():
    for edges in ("W","R","WR"):
        for put, take in itertools.product((None,0,1) if "W" in edges else (None,),
                                           (False,True) if "R" in edges else (False,)):
            yield Event(0, edges, put, take)


def exhaustive(horizon=8):
    # Include memory (even unread stale contents), all registers and oracle queue in the key.
    initial = (State((None, None)), ())
    frontier, seen = {initial}, {initial}
    counts, transitions = [1], 0
    actions = list(all_inputs())
    for _ in range(horizon):
        new = set()
        for state, queue in frontier:
            for event in actions:
                nxt, xfer = step(state, event)
                ref = deque(queue)
                audit(ref, 2, event, xfer)
                assert (nxt.wb-nxt.rb) % 4 == len(ref)
                assert nxt.full or len(ref) < 2
                assert nxt.empty or ref
                assert (state.wb ^ (state.wb>>1) ^ nxt.wb ^ (nxt.wb>>1)).bit_count() == xfer.wrote
                assert (state.rb ^ (state.rb>>1) ^ nxt.rb ^ (nxt.rb>>1)).bit_count() == xfer.read
                new.add((nxt, tuple(ref)))
                transitions += 1
        frontier = new - seen
        counts.append(len(frontier))
        seen.update(frontier)
        if not frontier:
            break
    return dict(depth=2, requested_horizon=horizon, actions=len(actions), newly_reached_by_distance=counts,
                states=len(seen), expanded_transitions=transitions, reached_fixed_point=not frontier)


def schedules():
    yield "harbor", *parse(json.loads((HERE/"examples/harbor.json").read_text()))
    presets = [("fast_writer",4,1,13,0), ("fast_reader",4,13,1,0), ("same_edges",8,3,3,0),
               ("offset",8,4,6,1), ("coprime",16,5,7,2)]
    for name, depth, wp, rp, phase in presets:
        events = []
        for t in range(2400):
            edges = ("W" if t%wp == 0 else "") + ("R" if t%rp == phase else "")
            if edges:
                events.append(Event(t,edges,t%65536 if "W" in edges else None,"R" in edges))
        yield name, depth, events
    rng = random.Random(918273)
    events = []
    for t in range(4000):
        edges = rng.choice(("W","R","WR"))
        put = rng.randrange(65536) if "W" in edges and rng.randrange(4) else None
        take = "R" in edges and bool(rng.randrange(4))
        events.append(Event(t, edges, put, take))
    yield "jitter", 4, events


def mutants():
    # Isolated source copies make failures observations of the mutated state machine.
    source = (HERE/"ferry.py").read_text()
    mutations = [
        ("one_top_bit", "full_mask = depth | (depth >> 1)", "full_mask = depth",
         [Event(t,"W",t) for t in range(3)]),
        ("coincident_new_pointer", "gray(s.wb) if re else", "gray(wb) if re else",
         [Event(0,"WR",19,True)] + [Event(t,"R",None,True) for t in range(1,5)]),
        ("bypass_stage", "s.w_to_r1 if re else", "gray(s.wb) if re else",
         [Event(0,"W",23)] + [Event(t,"R",None,True) for t in range(1,5)]),
    ]
    results = []
    with TemporaryDirectory() as tmp:
        for name, old, new, events in mutations:
            assert source.count(old) == 1
            path = Path(tmp)/f"{name}.py"
            path.write_text(source.replace(old,new))
            spec = importlib.util.spec_from_file_location(name,path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
            correct = run(2, events)
            s, ref = module.State((None,)*2), deque()
            first_difference = None
            violation = None
            mutant_reads = []
            for e, right in zip(events, correct["trace"]):
                s, x = module.step(s, e)
                if x.read:
                    mutant_reads.append(e.t)
                for key in ("full","empty","r_to_w1","r_to_w2","w_to_r1","w_to_r2"):
                    if first_difference is None and getattr(s,key) != right[key]:
                        first_difference = dict(t=e.t, register=key, correct=right[key], mutant=getattr(s,key))
                try:
                    audit(ref,2,e,x)
                except Violation as err:
                    violation = str(err)
                    break
            good_reads = [r["t"] for r in correct["trace"] if r["read"]]
            assert first_difference is not None
            if name == "one_top_bit":
                assert violation and "accepted write on full queue" in violation
            else:
                assert violation is None and mutant_reads[0] == good_reads[0]-1
            results.append(dict(mutation=name, depth=2, events=[{k:v for k,v in vars(e).items()
                                if v is not None and (k != "take" or v)} for e in events],
                                first_difference=first_difference, queue_violation=violation,
                                correct_read_times=good_reads, mutant_read_times=mutant_reads))
    return results


def verify():
    summaries = {}
    for name, depth, events in schedules():
        report = run(depth, events)
        summary = report["summary"]
        if name != "harbor":
            assert min(summary["write_wraps"], summary["read_wraps"]) >= 2
        assert summary["reads"]+len(report["remaining"]) == summary["writes"]
        summaries[name] = dict(depth=depth, events=len(events), **summary)
    assert summaries["fast_writer"]["conservative_writes"] > 0
    assert summaries["fast_reader"]["conservative_reads"] > 0
    assert summaries["same_edges"]["simultaneous_transfers"] > 0
    return dict(bounded=exhaustive(), schedules=summaries, mutants=mutants())


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--horizon", type=int, help="only run depth-2 enumeration up to this distance")
    args=parser.parse_args()
    if args.horizon is not None and args.horizon < 0:
        parser.error("horizon must be nonnegative")
    print(json.dumps(verify() if args.horizon is None else exhaustive(args.horizon), indent=2))
