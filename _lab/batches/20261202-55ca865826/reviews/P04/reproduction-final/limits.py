"""Run a complete outage then reconstruct coverage with actual returned GLS weights."""
import csv
import json
from pathlib import Path
from statistics import NormalDist
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
root=Path(sys.argv[1]).resolve()
with TemporaryDirectory() as tmp:
    cp=subprocess.run([sys.executable,"stress.py","demo/service.json","--units","4","--span","5",
                       "--out",tmp],cwd=root,capture_output=True,text=True,check=True)
    none=json.loads(cp.stdout)
cp=subprocess.run([sys.executable,"wedge.py","inspect","demo/unlisted-outage.json","--mask","unlisted witness"],
                 cwd=root,capture_output=True,text=True,check=True)
witness=json.loads(cp.stdout);ws=witness['cell_weights'];w=np.array([r['weight'] for r in ws])
rows=[]
with (root/"evidence/v3/covariance-grid.csv").open() as f:
    for row in csv.DictReader(f):
        r,d=map(float,(row["true_icc"],row["true_decay"]))
        # Cluster covariance of weighted period means, adding independent sampling variance.
        var=sum(float(x*x)*(1-r)/20 for x in w)
        for i,a in enumerate(ws):
            for j,b in enumerate(ws):
                if a['cluster']==b['cluster']:
                    var+=float(w[i]*w[j])*r*d**abs(a['period']-b['period'])
        coverage=2*NormalDist().cdf(NormalDist().inv_cdf(.975)*witness["se"]/np.sqrt(var))-1
        ref=float(row["exact_coverage"])
        assert abs(coverage-ref)<1e-12
        rows.append(dict(icc=r,decay=d,direct_coverage=float(coverage),stored=ref))
print(json.dumps(dict(all_cells_lost=none,grid=rows),indent=2))
