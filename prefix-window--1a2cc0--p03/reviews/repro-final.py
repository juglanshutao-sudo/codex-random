"""Third review of aa7291db. Run with the regenerated project path as argument."""
import csv
import gzip
import json
import math
from pathlib import Path
import subprocess
import sys

folder = Path(sys.argv[1])
for stage, reproduced in (("v1","reproduced"), ("v2","reproduced-notches"), ("v3","reproduced-noise")):
    files = sorted((folder/reproduced).iterdir())
    assert files
    for path in files:
        assert path.read_bytes() == (folder/"evidence"/stage/path.name).read_bytes(), path
    print(stage, "identical", [f.name for f in files])

def compare(*options):
    command = [sys.executable, "noise.py","compare",*map(str,options)]
    return json.loads(subprocess.check_output(command, cwd=folder, text=True))

# Independent per-bin formula for a complex tap with nonzero imaginary part, odd N and low SNR.
h, n, sigma = 0.17-0.31j, 19, 10**0.3
single = compare("--n",n,"--cp",7,"--tap","2:0.17-0.31j","--offset",2,"--snr-db",-3)
expected = {"zf": sigma/abs(h)**2, "regularized":sigma/(abs(h)**2+sigma)}
for key, target in expected.items():
    actual=single["equalizers"][key]["expected_mse"]
    print("single complex tap, -3 dB", key, actual, target)
    assert math.isclose(actual,target,rel_tol=1e-12)

with gzip.open(folder/"reproduced-noise/paired_noise.csv.gz","rt") as f:
    all_rows=list(csv.DictReader(f))
pairs={}
for row in all_rows:
    if row["channel"]=="flat" and row["offset"]=="0" and row["snr_db"]=="25":
        key=(int(row["data_seed"]),int(row["noise_draw"]))
        pairs.setdefault(key,{})[row["equalizer"]]=float(row["active_mse"])
losses = [(k,v) for k,v in pairs.items() if v["regularized"]>v["zf"]]
assert 0<len(losses)<len(pairs)
print("flat/0/25 dB, regularization had larger observed loss",len(losses),"of",len(pairs),"first",losses[0])
(seed,draw),first=losses[0]
replayed=compare("--channel","flat","--offset",0,"--snr-db",25,"--seed",seed,"--draw",draw)
for method,value in first.items():
    assert math.isclose(replayed["equalizers"][method]["active_mse"],value,rel_tol=1e-14)
# Derive all-bin score directly from QPSK and erasures, including signed cross terms.
worst=0.
for r in all_rows:
    active=int(r["usable_bins"])
    truth=(active*float(r["active_mse"])+(32-active))/32
    assert math.isclose(float(r["all_bin_mse"]),truth,rel_tol=2e-15,abs_tol=1e-15)
    pieces=sum(float(r[k]) for k in ("bias_mse","boundary_mse","noise_mse","bias_boundary_cross","signal_noise_cross"))
    mse=float(r["active_mse"])
    worst=max(worst,abs(mse-pieces)/max(1,mse))
assert worst<1e-12
print("all-bin erasure and signed closure rows",len(all_rows),"worst closure",worst)

# Final numerical fix b575a44c: odd-length, complex single path. Verify against
# decimal arithmetic both when binary64 intermediates overflow and when the result does.
from decimal import Decimal
for exponent in (78, 79, 82):
    scale = Decimal(10)**(-exponent)
    channel_power = 25*scale**2
    exact_var = ((Decimal("0.001") / channel_power)**2) / 19
    sample = compare("--n",19,"--cp",6,"--tap",f"3:3e-{exponent}+4e-{exponent}j",
                     "--offset",3,"--snr-db",30,"--seed",41,"--draw",9)
    measured=sample["equalizers"]["zf"]
    if exact_var > Decimal.from_float(sys.float_info.max):
        assert measured["conditional_variance"] is None
        assert measured["conditional_variance_status"]=="exceeds_float64_range"
    else:
        assert math.isclose(measured["conditional_variance"], float(exact_var),rel_tol=1e-13)
    assert math.isfinite(measured["active_mse"])
    assert math.isfinite(sample["equalizers"]["regularized"]["conditional_variance"])
    print("b575a44c complex single path",exponent,"decimal ZF variance",format(exact_var,".5E"),
          "JSON",measured["conditional_variance"])
