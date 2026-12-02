"""Differential test, trace invariants, malformed inputs and real CLI round trips."""
from contextlib import redirect_stdout, redirect_stderr
from itertools import permutations, product
from pathlib import Path
from tempfile import TemporaryDirectory
import io
import json
import random

from irving import solve, validate
from oracle import enumerate_stable
from roommates import main

HERE = Path(__file__).resolve().parent


def inspect_steps(report):
    table = {p: row.copy() for p, row in report["profile"].items()}
    for event in report["events"]:
        if event["kind"] == "phase1-complete":
            assert all(table[row[0]][-1] == p for p, row in table.items())
        if event["kind"] == "rotation":
            cycle = event["cycle"]
            assert len({p for p, _, _ in cycle}) == len(cycle)
            for i, (p, first, second) in enumerate(cycle):
                assert table[p][:2] == [first, second]
                assert table[second][-1] == cycle[(i + 1) % len(cycle)][0]
        for a, b in event.get("deleted", []):
            table[a].remove(b)
            table[b].remove(a)
    empty = sorted(p for p in table if not table[p])
    if report["result"]["status"] == "impossible":
        assert empty == report["result"]["empty"] and empty
    else:
        assert all(len(row) == 1 and table[row[0]] == [p] for p, row in table.items())


def compare(profile, stats):
    report = solve(profile)
    inspect_steps(report)
    result = report["result"]
    truth = enumerate_stable(profile)["solutions"]
    assert (result["status"] == "stable") == bool(truth), (profile, report, truth)
    if truth:
        assert result["pairs"] in truth
    label = result["status"] if truth else f"impossible-phase-{result['phase']}"
    stats[label] = stats.get(label, 0) + 1


def check_cli():
    def invoke(*args):
        stream = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(stream):
            return main(list(map(str, args))), stream.getvalue()
    with TemporaryDirectory() as tmp:
        saved = Path(tmp, "trace")
        for source in ("even-cycle", "odd-cycles", "workshop"):
            code, solved = invoke("solve", HERE / "samples" / (source + ".json"), "--save", saved)
            assert code == 0
            assert invoke("replay", saved) == (0, solved)
            assert "当前表" in invoke("replay", saved, "--step", 0)[1]
        bad = json.loads(saved.read_text())
        bad["events"][-1]["cycle"].reverse()
        saved.write_text(json.dumps(bad))
        assert invoke("replay", saved)[0] == 2
        assert invoke("replay", HERE / "evidence/stable.trace.json", "--step", -1)[0] == 2
        saved.write_text('{"A":["B"],"A":["B"],"B":["A"]}')
        assert invoke("solve", saved)[0] == 2
        code, output = invoke("check", HERE / "samples/even-cycle.json", HERE / "samples/unstable.json")
        assert code == 1 and len(json.loads(output)["blocking_pairs"]) == 4
        saved.write_text('[["A","B"],["A","D"]]')
        assert invoke("check", HERE / "samples/even-cycle.json", saved)[0] == 2


def run():
    for bad in [[], {}, {"A":[]}, {"A":["B"],"B":["B"]},
                {"A":["X"],"B":["A"]}, {"A":[["B"]],"B":["A"]},
                {"A":["B"],"B":["A"],"C":["A","B"]},
                {"A":["B","B","D"],"B":[],"C":[],"D":[]}]:
        try:
            validate(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    stats = {}
    compare({"甲":["乙"],"乙":["甲"]}, stats)
    people = list("ABCD")
    for rows in product(*(permutations(q for q in people if q != p) for p in people)):
        compare({p:list(row) for p, row in zip(people, rows)}, stats)
    print("n=2 (1), n=4 (6^4=1296), complete coverage", stats)
    rng = random.Random(20261202)
    for n, trials in [(6, 256), (8, 80), (10, 16)]:
        stats = {}
        for _ in range(trials):
            people = [str(i) for i in range(n)]
            profile = {p:rng.sample([q for q in people if q != p], n - 1) for p in people}
            compare(profile, stats)
        print(f"n={n}, samples={trials}, seed stream=20261202", stats)
    for n in [12, 64, 128]:
        people = [str(i) for i in range(n)]
        profile = {p:[str(i ^ 1)] + [q for q in people if q not in (p, str(i ^ 1))]
                   for i, p in enumerate(people)}
        report = solve(profile)
        assert report["result"]["status"] == "stable"
        assert len(report["result"]["pairs"]) == n // 2
    print("n=12,64,128 constructed mutual-first-choice perfect profiles checked")
    check_cli()
    print("CLI save/replay, bounded step, tamper, duplicate key, unstable and invalid matching checked")


if __name__ == "__main__":
    run()
