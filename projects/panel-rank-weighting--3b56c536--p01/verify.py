"""Cross-check exact optima and exercise the shipped commands and evidence."""
from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations
import json
from math import factorial
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
from experiment import generate
from panel import analyze

ROOT = Path(__file__).resolve().parent


def brute(profile, mode):
    """Score each permutation from unordered name pairs and raw ballot positions."""
    labels = sorted(profile["candidates"])
    sizes = Counter(b["group"] for b in profile["ballots"])
    pairs = list(combinations(labels, 2))
    # Encodings conserve each pair orientation. XOR counts exactly its disagreements.
    def encode(order):
        return sum((1 << i) for i, (x, y) in enumerate(pairs) if order.index(x) < order.index(y))
    votes = [(encode(b["order"]), Fraction(1, sizes[b["group"]] if mode == "group" else 1))
             for b in profile["ballots"]]
    first, best, witness = {}, None, None
    counts = Counter()
    for candidate_order in permutations(labels):
        encoded = encode(candidate_order)
        score = sum((encoded ^ vote).bit_count() * w for vote, w in votes)
        head = candidate_order[0]
        first[head] = min(score, first.get(head, score))
        if best is None or score < best:
            best, witness = score, candidate_order
            counts.clear()
        if score == best:
            counts[head] += 1
    return {"optimal_orders": sum(counts.values()), "optimal_orders_by_first": {x:counts[x] for x in labels},
            "objective": str(best), "loss_by_first": {x: str(v) for x, v in first.items()},
            "winners": sorted(x for x in first if first[x] == best), "witness": list(witness)}


def check_optimal_family():
    # Equal and reversed strict ballots make every permutation optimal.
    labels = list("ABCD")
    p = {"candidates":labels,"truth":labels,"ballots":[
        {"group":"a","order":labels},{"group":"b","order":labels[::-1]}]}
    for r in analyze(p).values():
        assert r.get("optimal_truth_distance_range") == [0,6], "missing range across 24 tied orders"
        assert r.get("optimal_orders") == 24
        assert r.get("optimal_orders_by_first") == {label:6 for label in labels}


def check_oracle():
    evaluations = profiles = 0
    for n in range(2, 8):
        for seed in range(3):
            rng = random.Random(170 * n + seed)
            labels = [f"item {i}" for i in range(n)]
            profile = {"candidates": labels, "ballots": [
                {"group": g, "order": rng.sample(labels, n)} for g in ("u", "u", "v", "w", "w", "w")]}
            output = analyze(profile)
            for mode in ("ballot", "group"):
                assert output[mode] == brute(profile, mode), (n, seed, mode)
                evaluations += factorial(n)
            for group in ("u", "v", "w"):
                additions = [b for b in profile["ballots"] if b["group"] == group] * 2
                duplicate = dict(profile, ballots=profile["ballots"] + additions)
                assert analyze(duplicate)["group"] == output["group"]
            profiles += 1
    print(f"Independent permutation oracle matched {profiles} profiles × 2 rules, {evaluations} scores.")
    print(f"Tripling every ballot of each group preserved all group results in {profiles * 3} checks.")


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", str(ROOT / "panel.py"), *args],
                          input=stdin, capture_output=True, text=True)


def check_edges():
    tie = {"candidates": ["β", "≡"], "truth": ["β", "≡"], "ballots": [
        {"group": "1", "order": ["β", "≡"]}, {"group": "2", "order": ["≡", "β"]}]}
    for score in analyze(tie).values():
        assert score["winners"] == ["β", "≡"] and score["credit"] == "1/2"
        assert score["witness_distance"] == 0
    # Published Preferential Voting Tools example with two optimal heads.
    fixture = {"candidates": list("012"), "ballots": [
        {"group": "g", "order": list(s)} for s in ["012"] * 3 + ["102"] + ["210"] * 2]}
    score = analyze(fixture)["ballot"]
    assert (score["winners"], score["objective"]) == (["0", "1"], "7")
    for broken in ("{", "null", "[]", '{"candidates":["A","B"],"ballots":[]}',
                   json.dumps(dict(tie, truth=["β", "X"])),
                   json.dumps(dict(tie, ballots=[{"group": " ", "order": ["β", "≡"]}])),
                   json.dumps(dict(tie, ballots=[{"group": "g", "order": ["β", "β"]}]))):
        r = cli("analyze", "-", stdin=broken)
        assert r.returncode == 2 and "Traceback" not in r.stderr and not r.stdout
    assert cli("analyze", str(ROOT / "does-not-exist.json")).returncode == 2
    assert cli("simulate", "--seed", "4", "--sizes", "-1").returncode == 2
    gen = cli("simulate", "--seed", "17000")
    assert gen.returncode == 0 and gen.stdout == (ROOT / "examples/profile.json").read_text()
    result = cli("analyze", "-", stdin=gen.stdout)
    assert result.returncode == 0 and result.stdout == (ROOT / "examples/analysis.json").read_text()
    probe = subprocess.check_output([sys.executable, "-B", str(ROOT / "probe.py")])
    assert probe == (ROOT / "evidence/probe.json").read_bytes()
    print("Published tied-winner fixture, Unicode ties, invalid profiles, CLI round trip and V0 probe passed.")


if __name__ == "__main__":
    check_optimal_family()
    check_oracle()
    check_edges()
    with TemporaryDirectory() as directory:
        generate(Path(directory))
        for name in ("trials.csv", "summary.json", "counterexamples.json"):
            assert (Path(directory) / name).read_bytes() == (ROOT / "evidence" / name).read_bytes(), name
    print("Reproduced all 480 held-out rows, summaries and four inspected cases byte for byte.")
