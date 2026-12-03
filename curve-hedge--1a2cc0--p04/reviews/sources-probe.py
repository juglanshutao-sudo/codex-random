"""Test whether an available cash-flow replica is selected by nearest-prior key matching."""
import csv
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()))
from curve_hedge import run
doc=json.loads(Path("examples/covered.json").read_text())
dates=[row[0] for row in doc["liabilities"]]
print("menu,strategy,rank,n_assets,gross,shape,100bp_surplus_pvbp")
for menu, assets in [('covered',doc["assets_years"]),('replica',dates),('replica_plus_3y',sorted(dates+[3]))]:
    result=run(dict(doc,assets_years=assets))
    for strategy in ('duration','key_rates'):
        p=result["positions"][strategy]
        for row in result["observations"]:
            if row['strategy']==strategy and row['shock_bp']==100 and row['shape'] in ('parallel','between_keys'):
                print(f"{menu},{strategy},{p['rank']},{len(assets)},{p['gross_pv_weight']:.6f},{row['shape']},{row['surplus_pvbp']:.9g}")
rows=list(csv.DictReader(open("evidence/grid.csv")))
paired={}
for row in rows:
    if row["shape"]=="between_keys" and float(row["shock_bp"]) and row["status"]=="matched":
        key=(row["curve"],row["menu"],row["shock_bp"])
        paired.setdefault(key,{})[row["strategy"]]=abs(float(row["surplus_pvbp"]))
both=[v for v in paired.values() if "duration" in v and "key_rates" in v]
print("pairs, higher key residual",len(both),sum(v['key_rates']>v['duration']+1e-8 for v in both))
