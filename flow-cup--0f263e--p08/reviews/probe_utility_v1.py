"""Independent CLI checks. Optional first argument points to a frozen Flow Cup directory."""
import csv
import hashlib
import json
import math
from decimal import Decimal as D
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

root = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
header = ['sample','test','tin','blows','tare_g','wet_g','dry_g','note']

def run(source, folder):
    r=subprocess.run([sys.executable,'-B',str(root/'flow.py'),str(source),str(folder)],capture_output=True,text=True)
    assert r.returncode==0,(r.returncode,r.stderr)
    report=json.loads((folder/'audit.json').read_text())
    assert report['input_sha256']==hashlib.sha256(source.read_bytes()).hexdigest()
    with (folder/'ledger.csv').open() as f:
        rows={r['sample']:r for r in csv.DictReader(f)}
    for row in rows.values():
        if row['chart']:
            chart=ET.parse(folder/row['chart'])
            assert chart.getroot().tag.endswith('}svg')
    return {s['sample']:s for s in report['samples']}, rows

def write_file(path, rows):
    with path.open('w',newline='') as f:
        c=csv.writer(f);c.writerow(header);c.writerows(rows)

def series(sample, counts, moisture, scale=1):
    for idx,(n,w) in enumerate(zip(counts,moisture)):
        yield [sample,'LL','L'+str(idx),n,D(10)*scale,(D(20)+D(w)/10)*scale,D(20)*scale,'']
    for idx,w in enumerate([18,19]):
        yield [sample,'PL','P'+str(idx),'',D(10)*scale,(D(20)+D(w)/10)*scale,D(20)*scale,'']

with tempfile.TemporaryDirectory() as t:
    d=Path(t)
    out,ledger=run(root/'examples/fhwa.csv',d/'fhwa')
    f=out['FHWA-B122']
    # Nine weights transcribed independently from FHWA Module B printed page 122.
    triples=[('22.59','29.81','27.95'),('23.22','34.18','31.25'),('17.13','26.26','23.71')]
    y=[]; x=list(map(math.log10,(27,22,17)))
    for obs,weights in zip(f['observations'],triples):
        a,b,c=map(D,weights)
        w=100*(b-c)/(c-a)
        assert tuple(obs[k] for k in ('tare_g','wet_g','dry_g'))==weights and abs(float(w)-obs['moisture_pct'])<1e-8
        y.append(float(w))
    n=len(x)
    slope=(n*sum(xi*yi for xi,yi in zip(x,y))-sum(x)*sum(y))/(n*sum(xi*xi for xi in x)-sum(x)**2)
    pred=sum(y)/n + slope*(math.log10(25)-sum(x)/n)
    assert abs(pred-f['ll_pct'])<1e-9 and ledger['FHWA-B122']['LL_pct_whole']=='35'
    print(f'FHWA independently solved LL25={pred:.9f}%, published 36.3%, difference {pred-36.3:+.9f} pp')
    rows=list(series('CONTROL',[15,25,35],[40,34,28]))
    rows+=list(series('SCALE',[15,25,35],[40,34,28],1000))
    rows+=list(series('EXTRA',[26,30,35],[40,34,28]))
    rows+=list(series('INVERT',[15,25,35],[40,5,35]))
    rows+=list(series('BAD',[15,25,35],[40,34,28]))
    rows[-5][6]=10
    rows+=[['NP','NP','','','','','','could not roll'],['CONFLICT','NP','','','','','','could not roll'],
           ['CONFLICT','PL','A','','10','21.8','20','']]
    src=d/'cases.csv'; write_file(src,rows)
    out,ledger=run(src,d/'results')
    assert out['CONTROL']['status']=='READY' and out['CONTROL']['ll_pct']==out['SCALE']['ll_pct']
    assert out['NP']['pi_basis']=='OPERATOR_OBSERVATION' and not out['NP']['chart']
    assert out['CONFLICT']['pi'] is None and any(i['code']=='NP_CONFLICT' for i in out['CONFLICT']['issues'])
    for case,code in [('EXTRA','EXTRAPOLATION'),('BAD','MASS_ORDER')]:
        assert out[case]['ll_pct'] is None and out[case]['pl_whole']==19
        assert any(i['code']==code and i['lines'] for i in out[case]['issues'])
    chart=ET.parse(d/'results'/out['EXTRA']['chart'])
    assert any(n.get('stroke-dasharray')=='4 4' for n in chart.iter() if n.get('stroke')=='#a86435')
    print('7 samples: unit-scale invariance, no extrapolated LL, blank PI for bad LL, operator NP vs conflict; CSV/JSON/SVG reopened')
    r=out['INVERT']
    print('INVERT: status',r['status'],'LL',r['ll_whole'],'PL',r['pl_whole'],'PI',r['pi'],'issues',r['issues'])
    print('INVERT: fit LL25',r['fit']['diagnostic_ll25'],'direct observation',r['observations'][1]['moisture_pct'],'%; residual',r['observations'][1]['residual_pp'],'pp')
    print('FHWA PL-missing line references',f['issues'])
