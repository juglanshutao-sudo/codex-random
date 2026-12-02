"""C reaggregation of fresh V1 per-cell/per-pair numeric rows."""
from pathlib import Path
import json,csv,numpy as np
HERE=Path(__file__).resolve().parent
s=json.loads((HERE/'independent-summary.json').read_text())
fixed=list(csv.DictReader((HERE/'study/fixed.csv').open()))
matched=list(csv.DictReader((HERE/'study/matched.csv').open()))
checks=[]
for sign in (-1,1):
    for n in (10,20,40):
        a,b=[next(r for r in fixed if int(r['sign'])==sign and float(r['drive'])==0 and int(r['steps'])==n and r['method']=='rattle' and float(r['tolerance'])==tol) for tol in (1e-8,1e-12)]
        cr=float(a['max_length_m'])/float(b['max_length_m'])
        er=float(a['endpoint_m'])/float(b['endpoint_m'])
        checks.append({'sign':sign,'steps':n,'constraint_ratio':cr,'endpoint_ratio':er,'H1_pass':cr>=1000 and er<2})
med={method:float(np.median([float(r['return_norm_m']) for r in matched if r['method']==method])) for method in ('rattle','rk4')}
s['legacy_independent_aggregation']={'H1_pairs':checks,'H1_all_pass':all(r['H1_pass'] for r in checks),'H2_medians_m':med,'H2_supported':med['rattle']<med['rk4']}
(HERE/'independent-summary.json').write_text(json.dumps(s,indent=2)+'\n')
print(json.dumps(s['legacy_independent_aggregation'],indent=2))
