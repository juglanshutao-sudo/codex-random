"""Independent library comparison, edge cases and archive integrity."""
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from scipy.signal import coherence as oracle
from spectral import Setup, segment_fft, coherence

root = Path(__file__).resolve().parent
rng = np.random.default_rng(146)
errors = []
for length in (63,64):
    for hop in (length,length//2,length//4):
        for window in ("hann","hamming","boxcar"):
            s = Setup(n=261,length=length,hop=hop,window=window)
            x,y = rng.normal(size=(2,s.n))
            _, ref = oracle(x,y,window=s.taper,nperseg=s.length,noverlap=s.length-s.hop,detrend=False)
            got = coherence(segment_fft([x,y],s))
            errors.append(float(np.max(abs(ref-got))))
            np.testing.assert_allclose(ref,got,atol=2e-13,rtol=0)
            extreme = coherence(segment_fft([x*1e250,y*1e-250],s))
            np.testing.assert_allclose(extreme,got,atol=2e-13,rtol=0)
print(f"SciPy: {len(errors)} all-frequency checks, max absolute error {max(errors):.3g}")
s = Setup(hop=64)
keff,a,b = s.thresholds()
assert keff == 4 and a == b and abs(a-(1-.05**(1/3)))<1e-14
assert np.isnan(coherence(segment_fft(np.zeros((2,256)),s))).all()
for params in [dict(n=64),dict(bin=32),dict(bin=0),dict(hop=0),dict(alpha=1)]:
    try:
        Setup(**params)
    except ValueError:
        continue
    raise AssertionError(params)
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    def call(*args):
        return subprocess.run([sys.executable,"-B",root/"coherence_lab.py",*args],capture_output=True,text=True)
    np.savetxt(tmp/"zero.csv",np.zeros((128,2)),delimiter=",")
    bad = call("measure",tmp/"zero.csv")
    assert bad.returncode == 2 and not bad.stdout and "zero energy" in bad.stderr
    assert call("simulate","--out",tmp).returncode == 2
    f = tmp/"segments.csv"
    demo = call("measure",root/"examples/pair.csv","--fs","128","--segments",f)
    assert demo.returncode == 0,demo.stderr
    saved = json.loads(demo.stdout)
    coeffs = np.loadtxt(f,delimiter=",",skiprows=1)
    x,y = coeffs[:,1]+1j*coeffs[:,2],coeffs[:,3]+1j*coeffs[:,4]
    assert abs(abs(np.vdot(x,y))**2/(np.vdot(x,x)*np.vdot(y,y))-saved["msc"]) < 1e-14
    assert saved["reject_K"] and not saved["reject_effective"]
    assert call("measure",root/"examples/pair.csv","--segments",f).returncode == 2
print("Edges, no-overwrite CLI and coefficient reconstruction passed")
base = root/"results/formal"
with (base/"summary.csv").open() as f:
    summary = {r["case"]:r for r in csv.DictReader(f)}
counts = {k:[0,0,0] for k in summary}
with gzip.open(base/"trials.csv.gz","rt") as f:
    for row in csv.DictReader(f):
        name = row["case"]
        info = summary[name]
        n,a,b = counts[name]
        m = float(row["msc"])
        ar = int(m>float(info["baseline_threshold"]))
        br = int(m>float(info["effective_threshold"]))
        assert [int(row[k]) for k in ("trial","reject_K","reject_effective")] == [n,ar,br]
        counts[name] = [n+1,a+ar,b+br]
for name, count in counts.items():
    assert count == [int(summary[name][k]) for k in ("trials","baseline_count","effective_count")]
print(f"Archive reconciled: {len(counts)} cases / {sum(c[0] for c in counts.values())} record-condition observations")
