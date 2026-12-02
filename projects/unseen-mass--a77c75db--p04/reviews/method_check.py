"""Replay integer tickets; derive labels, fixed-target errors and binomial MSE independently."""
from collections import defaultdict
import csv
from hashlib import sha256
import math
from pathlib import Path
from random import Random
import numpy as np

def weights(family):
    if family=="zipf":
        return 65536//np.arange(1,257)
    if family=="head-half":
        return np.array([255]+[1]*255)
    if family=="staircase":
        return 1<<((255-np.arange(256))//16)
    return np.ones(256,dtype=int)


def draw(key, kind, count, cum):
    rng = Random(int(sha256((key+"/"+kind).encode()).hexdigest(),16))
    tickets = [rng.randrange(int(cum[-1])) for _ in range(count)]
    return np.searchsorted(cum,tickets,side="right")


grouped = defaultdict(list)
raw = list(csv.DictReader(Path("evidence/trials.csv").read_text().splitlines()))
for r in raw:
    seed, n, b, rep, m = [int(r[c]) for c in ("seed","n","block","replicate","holdout_n")]
    family = r["family"]
    w = weights(family)
    key = f"{seed}/{family}/{n}/{b}/{rep}"
    cum = np.cumsum(w)
    blocks = draw(key,"train",n//b,cum)
    hold = draw(key,"holdout",m,cum)
    freq = np.bincount(np.repeat(blocks,b),minlength=len(w))
    truth = w[freq==0].sum()/w.sum()
    expected = [(freq>0).sum(),(freq==1).sum(),(freq==b).sum(),(freq[hold]==0).sum(),
                w[freq==0].sum(),w.sum()]
    fields = ("seen","singleton_labels","singleton_blocks","holdout_novel","unseen_weight","total_weight")
    assert expected == [int(r[c]) for c in fields]
    grouped[(family,n,b)].append((truth,0,expected[1]/n,expected[2]/(n//b),expected[3]/m))
assert all(len(rows)==512 for rows in grouped.values())

max_delta = 0.
ratio = []
repairs = []
for r in csv.DictReader(Path("evidence/conditions.csv").read_text().splitlines()):
    name,n,b = r["family"],int(r["n"]),int(r["block"])
    data = np.array(grouped[(name,n,b)])
    column = {"zero":1,"good_turing":2,"block_gt":3,"holdout":4}[r["method"]]
    truth = data[:,0]
    err = data[:,column]-truth
    p = weights(name) / weights(name).sum()
    mean_truth = np.sum(p*(1-p)**(n//b))
    bias_gt = np.sum(p*p*(1-p)**(n//b-1))
    exact = [0,-mean_truth,bias_gt if b==1 else -mean_truth,bias_gt,0][column]
    actual = [truth.mean(),mean_truth,err.mean(),exact,err.std(ddof=1)/math.sqrt(len(err)),
              abs(err).mean(),np.sqrt(np.mean(err*err))]
    cols = ("mean_truth","expected_truth","bias","expected_bias","bias_mcse","mae","rmse")
    max_delta = max(max_delta,max(abs(measured-float(r[col])) for measured,col in zip(actual,cols)))
    if column==4:
        # Conditional binomial variance holds for an independent holdout at fixed training.
        predicted = np.mean(truth*(1-truth))/128
        ratio.append(np.mean(err**2)/predicted)
    if column==3 and b==4:
        repairs.append(np.mean(abs(err)-truth))
print(f"{len(raw)} integer-ticket trials; {len(grouped)} conditions x 512; all six exported counts matched")
print(f"64 x 7 numeric summaries, max abs discrepancy {max_delta:.3g}")
print(f"holdout MSE / mean(M*(1-M)/128) range {min(ratio):.4f}..{max(ratio):.4f}")
print(f"8 paired repaired-minus-naive MAE gaps at b=4, range {min(repairs):.5f}..{max(repairs):.5f}")
print("README.md exists",Path("README.md").is_file())
assert max_delta < 1e-12 and max(repairs) < 0
