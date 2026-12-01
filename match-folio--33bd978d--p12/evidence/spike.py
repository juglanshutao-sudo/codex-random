"""Check scoring on held-out real links, randomly crossed links and a greedy trap."""
from pathlib import Path
import statistics
import sys
base = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base))
from linkage import assign, fit, ledger, parse_csv, score

d = base / "data"
model = fit(d/"train_L.csv", d/"train_R.csv", d/"labels.csv")
left, _ = ledger(d/"heldout_L.csv")
right, _ = ledger(d/"heldout_R.csv")
gold, _ = parse_csv(d/"gold.csv",("left_id","right_id"))
true, crossed = [], []
for i, pair in enumerate(gold):
    a = left[pair["left_id"]]
    true.append(score(a,right[pair["right_id"]],model,.0125)[0])
    crossed.append(score(a,right[gold[(i+1)%len(gold)]["right_id"]],model,.0125)[0])
print("labels:", model["counts"])
print("48 held-out gold median posterior:",round(statistics.median(true),6))
print("48 crossed median posterior:",round(statistics.median(crossed),8))
assert statistics.median(true) > statistics.median(crossed)
print("greedy trap [[9,8],[8,1]]:", sorted(assign([[9,8],[8,1]])))
assert sorted(assign([[9,8],[8,1]])) == [(0,1),(1,0)]
