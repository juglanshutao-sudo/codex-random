"""Recompute membership, full-score masking, and flat-channel means from raw rows."""
import csv
import gzip
from collections import defaultdict
from math import fsum

with gzip.open("evidence/v3/paired_noise.csv.gz","rt") as source:
    rows=list(csv.DictReader(source))
pairs=defaultdict(set)
for row in rows:
    key=tuple(row[k] for k in ("channel","offset","snr_db","data_seed","noise_draw"))
    pairs[key].add(row["equalizer"])
assert len(rows)==2*len(pairs) and all(k=={"zf","regularized"} for k in pairs.values())
print("unique matched pairs",len(pairs))
flat=[r for r in rows if (r["channel"],r["offset"],r["snr_db"],r["equalizer"])==("flat","0","25","regularized")]
n0=10**(-25/10)
emp=fsum(float(r["active_mse"]) for r in flat)/len(flat)
print("flat 25dB finite mean, analytic",emp,n0/(1+n0))
null=[r for r in rows if r["channel"]=="null"]
off=max(abs(float(r["all_bin_mse"])-(28*float(r["active_mse"])+4)/32) for r in null)
print("all null rows: mask-score identity",len(null),off)
for db in ("25","40"):
    subset=[r for r in rows if (r["channel"],r["offset"],r["snr_db"],r["equalizer"])==("deep","-5",db,"regularized")]
    print("deep early",db,fsum(float(r["active_mse"]) for r in subset)/len(subset))
