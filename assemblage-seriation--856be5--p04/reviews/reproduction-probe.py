"""Independent reanalysis by /root/research_replication_final. Run from project root."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile

args = argparse.ArgumentParser()
for name in ("main","extra","v1"):
    args.add_argument(name, type=Path)
a = args.parse_args()
for replay, bundle in [(a.main, Path("evidence/v2/study")), (a.v1, Path("evidence/v1/study"))]:
    files = [p for p in replay.rglob("*") if p.is_file()]
    assert {p.relative_to(replay) for p in files} == {p.relative_to(bundle) for p in bundle.rglob("*") if p.is_file()}
    assert all(p.read_bytes() == (bundle/p.relative_to(replay)).read_bytes() for p in files)
    print("identical study bundle",str(bundle),len(files),hashlib.sha256((replay/"trials.jsonl").read_bytes()).hexdigest()[:16])
assert a.extra.read_bytes() == Path("evidence/v3/next-pair.json").read_bytes()

def run(*args):
    result = subprocess.run([sys.executable,"-B",*args], check=True, text=True, capture_output=True)
    return json.loads(result.stdout)

def oracle(names, obs, constraints):
    def gaps(order):
        total = 0
        for j in range(len(next(iter(obs.values())))):
            column = "".join(str(obs[n][j]) for n in order).strip("0")
            total += column.count("0")
        return total
    perms = list(itertools.permutations(names))
    costs = [gaps(order) for order in perms]
    best = min(costs)
    allowed = [order for order,n in zip(perms,costs) if n == best and
               all(order.index(x) < order.index(y) for x,y in constraints)]
    splits = {}
    for x,y in itertools.combinations(sorted(names),2):
        k = sum(o.index(x) < o.index(y) for o in allowed)
        if 0 < k < len(allowed):
            splits[(x,y)] = (k,len(allowed)-k)
    return best,allowed,splits

def check(path, constraints):
    with path.open() as f:
        records = list(csv.reader(f))[1:]
    obs = {r[0]:tuple(map(int,r[1:])) for r in records}
    best,orders,splits = oracle(list(obs),obs,constraints)
    known = list(itertools.chain.from_iterable(("--before",x,y) for x,y in constraints))
    r = run("next_pair.py", str(path), *known)
    assert r["minimum_gaps"] == best and r["survivors"] == len(orders)
    got = {tuple(d["pair"]):(d["a_before_b"],d["b_before_a"]) for d in r.get("alternatives",[])}
    assert splits == got
    if splits:
        choice = min(splits, key=lambda p:(max(splits[p]), p))
        assert list(choice) == r["best"]["pair"] and max(splits[choice]) == r["best"]["worst_remaining"]
    if not orders:
        assert r["status"] == "inconsistent_with_all_optima"
    return best,len(orders),r.get("best")
study = [json.loads(x) for x in (a.main/"trials.jsonl").read_text().splitlines()]
for row in study:
    truth = row["truth"]
    def loss(order):
        inverted = sum(truth.index(x) > truth.index(y) for x,y in itertools.combinations(order,2))
        return min(inverted,len(order)*(len(order)-1)//2-inverted)
    assert loss(row["representative"]) == row["exact_distance"] and loss(row["baseline"]) == row["greedy_distance"]
wins = [r for r in study if r["exact_distance"] > r["greedy_distance"]]
for rec,label in [(wins[0],"counterexample"),(next(r for r in wins if r["fn"] or r["fp"]),"perturbed-counterexample")]:
    sc = json.loads((a.main/label/"scenario.json").read_text())
    assert all(sc[k] == rec[k] for k in ("seed","fn","fp","width"))
    print("recomputed first greedy win",label,rec["width"],rec["fn"],rec["fp"],rec["seed"],rec["exact_distance"],rec["greedy_distance"])
print("Compiègne anchored exhaustive check",check(Path("examples/compiegne.csv"),[("S-KU","S-VA")]))

with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp)/"case.csv"
    letters = list("ABCDE")
    rng = Random(58177)
    cases = [[[0] for _ in letters]] + [[[rng.randrange(2) for _ in range(6)] for _ in letters] for _ in range(12)]
    checks = 0
    for num,matrix in enumerate(cases):
        with dest.open("w",newline="") as f:
            w = csv.writer(f)
            w.writerow(["ID"]+[str(i) for i in range(len(matrix[0]))])
            w.writerows([[n,*row] for n,row in zip(letters,matrix)])
        for known in ([],[("A","E")],[("A","E"),("E","B")],[("A","B"),("B","A")]):
            got = check(dest,known)
            if num == 0:
                print("all-zero independent counterexample",known,got)
            checks += 1
    print("full exhaustive small-matrix comparisons",checks,"direct permutations per case",120)

