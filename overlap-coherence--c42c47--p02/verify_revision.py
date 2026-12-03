"""Roundoff regressions, independent split reconstruction and review reproductions."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from spectral import Setup, coherence, segment_fft
from calibration import empirical_cutoff
from study import run_condition

ROOT=Path(__file__).resolve().parent
def cli(*args):
    return subprocess.run([sys.executable,"-B",ROOT/"coherence_lab.py","measure",*args],
                          capture_output=True,text=True)

with tempfile.TemporaryDirectory() as path:
    path=Path(path)
    t = np.arange(256)
    tone = np.cos(2*np.pi*2*t/64)
    def save(x,y):
        np.savetxt(path/"pair.csv",np.column_stack([x,y]),delimiter=",")
        return path/"pair.csv"
    for x,y in [(np.ones(256),np.ones(256)),((-1.)**t,(-1.)**t),(np.ones(256),tone)]:
        rejected = cli(save(x,y),"--bin","2","--segments",path/"coeff.csv")
        assert rejected.returncode==2 and "numerical resolution" in rejected.stderr
        assert not rejected.stdout and not (path/"coeff.csv").exists()
    for x,y in [(tone*1e-250,tone*1e250),(1+1e-11*tone,1-1e-11*tone)]:
        accepted=cli(save(x,y),"--bin","2")
        assert accepted.returncode==0 and json.loads(accepted.stdout)["msc"]>.999999
    assert cli(save(tone,tone),"--bin","2","--null-phi","0","--cal-trials","10").returncode==2
print("Three unresolved pairs withheld both decision and file; both weak resolved pairs passed")

base = ROOT/"results/heldout"
def rows(name):
    with (base/name).open() as f:
        return list(csv.DictReader(f))
cases=rows("conditions.csv")
with np.load(base/"scores.npz",allow_pickle=False) as z:
    fit,blank,signal = z["fit"],z["null"],z["signal"]
assert fit.shape==(32,4095) and blank.shape==signal.shape==(32,4096)
for i,r in enumerate(cases):
    t,k = empirical_cutoff(fit[i],float(r["alpha"]))
    assert t==float(r["threshold_model"]) and k==int(r["rank"])
for r in rows("heldout.csv"):
    sample=blank if r["arm"]=="null" else signal
    assert int((sample[int(r["index"])]>float(r["threshold"])).sum())==int(r["count"])
for r in rows("misspecified.csv"):
    assert int((blank[int(r["test_index"])]>float(cases[int(r["fit_index"])]["threshold_model"])).sum())==int(r["count"])
for r in rows("paired.csv"):
    sample=blank if r["arm"]=="null" else signal
    a,b=[sample[i]>float(cases[i]["threshold_model"]) for i in (int(r["base_index"]),int(r["overlap_index"]))]
    assert np.count_nonzero(a & ~b)==int(r["base_only"]) and np.count_nonzero(~a & b)==int(r["overlap_only"])
m = json.loads(cli(ROOT/"examples/pair.csv","--fs","128","--null-phi","0").stdout)
assert m==json.loads((ROOT/"examples/model-measurement.json").read_text())
i=next(i for i,r in enumerate(cases) if r["phi"]=="0.0" and r["hop"]=="16" and r["bin"]=="8" and r["group"]=="factorial")
assert m["threshold_model"]==float(cases[i]["threshold_model"])
assert m["monte_carlo_p"]==(1+int((fit[i]>=m["msc"]).sum()))/4096
print("32 split datasets reconciled · 192 held-out counts · 18 mismatches · 18 paired contrasts")

odd=rows("odd_edges.csv")
assert [int(r["count"]) for r in odd]==[850,829,834,810,822,923]
assert abs(float(odd[2]["white_impropriety"]))<1e-12
assert abs(float(odd[5]["white_impropriety"])-2/3)<1e-12
class Sink:
    def writerow(self,row):
        pass
for phi,hop,b,expect in [(0,16,1,173),(0,16,8,176),(0,64,1,207),(0,64,8,203),
                         (.98,16,1,586),(.98,16,8,177),(.98,64,1,285),(.98,64,8,205)]:
    r=run_condition(("check",Setup(hop=hop,bin=b),phi,0.),Sink(),4096,73021)
    assert r["effective_count"]==expect
for phi,b,expect in [(-.98,31,547),(-.98,1,155)]:
    r=run_condition(("check",Setup(bin=b),phi,0.),Sink(),4096,728201)
    assert r["effective_count"]==expect
print("Review reproductions: 6 odd-window rows, 8 crossed-factor rows, 2 negative-AR rows")

# Discarded samples cannot participate in amplitude normalization or any decision.
for length, hop in [(64, 16), (63, 21)]:
    used = length + 8 * hop
    body = np.random.default_rng(818).normal(size=(3, 2, used))
    setup = Setup(n=used, length=length, hop=hop)
    expected = segment_fft(body, setup)
    for tail_size in (1, hop-1):
        tail = np.full((3, 2, tail_size), 1e300)
        extended = np.concatenate([body, tail], axis=-1)
        actual = segment_fft(extended, Setup(n=used+tail_size, length=length, hop=hop))
        np.testing.assert_array_equal(actual, expected)
        np.testing.assert_array_equal(coherence(actual), coherence(expected))
print("Discarded tails of up to hop-1 extreme samples leave all complex coefficients and MSC unchanged")

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    body = np.random.default_rng(90210).standard_normal((256,2))
    receipts = []
    for label, tail in [("zero", 0.), ("large", 1e85)]:
        data = folder/(label+".csv")
        coef = folder/(label+"-coefficients.csv")
        np.savetxt(data, np.vstack([body, [tail,tail]]), delimiter=",")
        result = cli(data, "--bin", "8", "--segments", coef, "--null-phi", "0", "--cal-trials", "127")
        assert result.returncode == 0, result.stderr
        receipt = json.loads(result.stdout)
        assert receipt["normalization_peak_per_channel"] == abs(body).max(axis=0).tolist()
        receipts.append((receipt, coef.read_bytes()))
    assert receipts[0] == receipts[1]
    print("Tail CLI matched: MSC", receipts[0][0]["msc"], "K", receipts[0][0]["k"],
          "peaks", receipts[0][0]["normalization_peak_per_channel"])

# Varying the tail length must also preserve the fitted cutoff and finite-sample p.
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    pair = np.loadtxt(ROOT/"examples/pair.csv", delimiter=",")
    reference = None
    for tail in (0, 2, 15):
        path, coef = folder/f"{tail}.csv", folder/f"coeff-{tail}.csv"
        np.savetxt(path, np.vstack([pair,np.full((tail,2),1e305)]), delimiter=",")
        result = cli(path,"--segments",coef,"--null-phi","0")
        assert result.returncode == 0, result.stderr
        receipt = json.loads(result.stdout)
        assert receipt.pop("discarded_tail") == tail
        if reference is None:
            reference = receipt, coef.read_bytes()
        assert (receipt,coef.read_bytes()) == reference
    print("Tail lengths 0/2/15: threshold",receipt["threshold_model"],"p",receipt["monte_carlo_p"],
          "reject",receipt["reject_model"],"MSC",receipt["msc"])
