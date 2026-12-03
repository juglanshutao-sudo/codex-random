"""Independent V1 audit by /root/review_literature. Run at the project root."""
import csv
import json
import math
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

read=lambda path: list(csv.DictReader(open(path)))
r=read("demo/study/replicates.csv")
for length in (1,80):
    selected=[i for i in r if (i["length_km"],i["g0"],i["sigma_true_m"])==(str(length),"1","50") and int(i["n"])>=3]
    d=[abs(float(i["strip_per_km2"])-30)-abs(float(i["corrected_per_km2"])-30) for i in selected]
    avg=statistics.mean(d)
    band=1.96*statistics.stdev(d)/math.sqrt(len(d))
    print("length",length,"n>=3",len(d),"gain",avg,"interval",avg-band,avg+band)
y=[float(i["distance_m"]) for i in read("demo/survey/detections.csv")]
h=lambda x: math.exp(-.5*(x/50)**2)
n=10000
width=100/n
mu=width*sum(h(width*(i+.5)) for i in range(n))
for r in read("demo/study/ridge.csv"):
    k=2*80*float(r["density_per_km2"])*float(r["g0"])/1000
    ll=-k*mu+sum(math.log(k*h(v)) for v in y)
    assert abs(ll-float(r["loglik"]))<1e-6
print("ridge n",len(y),"mu",mu,"loglik",ll)
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/"three.csv"
    for last in ("14.999999","15","15.000001"):
        f.write_text("distance_m\n40\n24\n"+last+"\n")
        result=json.loads(subprocess.check_output([sys.executable,"transect.py","fit",str(f),"--length-km","1","--width-m","49"]))
        print(last,result)
