"""Deterministic acceptance experiments. Prints raw per-trial observations, fails on disagreement."""
from collections import Counter
from pathlib import Path
import json
import random

from engine import Stream
from rules import Program

HERE = Path(__file__).parent
REACH = Program((HERE / "demo/dependency.dl").read_text())
ROOT = Program((HERE / "demo/rooted.dl").read_text())


def print_record(**values):
    print(json.dumps(values, sort_keys=True))


def check_cycle():
    s = Stream(ROOT, True)
    for name, row in [("root", ["a"]), ("dep", ["a", "b"]), ("dep", ["b", "a"])]:
        s.update(0, name, row, 1)
    s.advance(1)
    s.update(1, "root", ["a"], -1)
    result, = s.advance(2)
    assert s.snapshot(0) == [("active", ("a",)), ("active", ("b",))]
    assert not s.snapshot(1)
    print_record(test="cycle", removed=result["removed"], maintenance=result["maintenance"])


def check_atomic():
    s = Stream(REACH, True)
    s.update(3, "dep", ["a", "b"], 1)
    s.update(5, "dep", ["a", "b"], -2)
    try:
        s.advance(7)
    except ValueError as e:
        print_record(test="atomic_negative_prefix", error=str(e))
    else:
        raise AssertionError("accepted negative count")
    assert not s.history and s.frontier == 0 and not s.counts
    s.update(5, "dep", ["a", "b"], 1)
    s.advance(7)
    assert s.snapshot(4) == [("depends", ("a", "b"))] and not s.snapshot(6)
    try:
        s.update(6, "dep", ["a", "b"], 1)
    except ValueError as e:
        print_record(test="closed_input", error=str(e))
    else:
        raise AssertionError("accepted sealed event")


def check_language():
    p = Program('input token/3\ninput key/1\noutput found\n'
                'seed(X) :- token(X,X,"yes").\n'
                'marked(X) :- seed(X).\nseed(X) :- marked(X).\n'
                'found("tag",X) :- key(X), marked(X).')
    s = Stream(p, True)
    for row in [["a", "a", "yes"], ["b", "c", "yes"], ["d", "d", "no"]]:
        s.update(0, "token", row, 1)
        s.update(0, "key", row[:1], 1)
    s.advance(1)
    assert s.snapshot(0) == [("found", ("tag", "a"))]
    s.update(1, "token", ["a", "a", "yes"], -1)
    rec, = s.advance(2)
    assert not s.snapshot(1)
    print_record(test="mutual_recursion_constants_projection", removed=rec["removed"])


def expected(edges):
    # Graph-only third baseline, independent of rule and join evaluation.
    reachable = set()
    for start in {a for a, _ in edges}:
        todo = [start]
        while todo:
            step = todo.pop()
            for a, b in edges:
                if a == step and (start, b) not in reachable:
                    reachable.add((start, b))
                    todo.append(b)
    return {("depends", row) for row in reachable}


def check_random(seed):
    rng = random.Random(seed)
    updates, truth = [], []
    counts = Counter()
    for t in range(8):
        for _ in range(4):
            edge = (rng.choice("abcde"), rng.choice("abcde"))
            sign = rng.choice([1, -1]) if counts[edge] else 1
            counts[edge] += sign
            updates.append((t, "dep", list(edge), sign))
        truth.append(expected({r for r in counts if counts[r]}))
    observations = []
    for _ in range(2):
        rng.shuffle(updates)
        s = Stream(REACH, True)
        for event in updates:
            s.update(*event)
        outputs = s.advance(len(truth))
        previous = set()
        for rec, target in zip(outputs, truth, strict=True):
            assert set(s.snapshot(rec["time"])) == target
            assert set(rec["added"]) == target - previous
            assert set(rec["removed"]) == previous - target
            previous = target
        observations.append(outputs)
    assert observations[0] == observations[1]
    print_record(test="arrival_permutations", seed=seed, versions=len(truth),
                 final_rows=len(truth[-1]), tuple_visits=[r["maintenance"]["tuple_visits"] for r in outputs])


def check_locality(n):
    s = Stream(REACH)
    for row in [["a", "l"], ["a", "r"], ["l", "b"], ["r", "b"]]:
        s.update(0, "dep", row, 1)
    for i in range(n):
        s.update(0, "dep", [f"p{i}", f"q{i}"], 1)
    s.advance(1)
    s.update(1, "dep", ["a", "l"], -1)
    record, = s.advance(2)
    assert record["removed"] == [("depends", ("a", "l"))]
    print_record(test="locality", unrelated_edges=n, maintenance=record["maintenance"])
    return record["maintenance"]


def main():
    check_cycle()
    check_atomic()
    check_language()
    for seed in range(32):
        check_random(seed)
    work = [check_locality(n) for n in (0, 10, 100, 1000)]
    assert all(row == work[0] for row in work)
    print_record(status="pass", randomized_seeds=32, randomized_closed_versions=32*8*2)


if __name__ == "__main__":
    main()
