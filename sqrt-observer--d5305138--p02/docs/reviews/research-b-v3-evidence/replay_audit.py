from pathlib import Path
import json,csv,gzip,statistics
import numpy as np
from sqrt_observer.core import Tracker
E=Path(__file__).parent
prod=Path('evidence/attribution')
files=('inputs.json','cases.json','attribution.csv','dominance.json','summary.json')
for f in files:assert (E/'attribution'/f).read_bytes()==(prod/f).read_bytes(),f
cases=json.loads((E/'attribution/cases.json').read_text()); inputs=json.loads((E/'attribution/inputs.json').read_text())
rows=list(csv.DictReader((E/'attribution/attribution.csv').open()))
parsed=[]
for row in rows:
    r={**row,'step':int(row['step'])}
    for k in ('total','input','arithmetic','cosine','closure'):r[k]=None if row[k]=='' else float(row[k])
    parsed.append(r)
for c in cases:
    i=inputs[c['case']]; t=Tracker(i['model'],c['method'],c['dtype'],i['scale'])
    for key,value in c['stored'].items():
        a=np.asarray(value,dtype=c['dtype']); b=getattr(t,key)
        assert a.shape==b.shape and a.tobytes()==b.tobytes()
    rs=[r for r in parsed if all(r[k]==c[k] for k in ('case','method','dtype'))]
    assert len(rs)==3*c['accepted']
    assert sorted(set(r['step'] for r in rs))==list(range(1,c['accepted']+1))
    for r in rs:
        if not c['initial_psd']['valid']:assert all(r[k] is None for k in ('input','arithmetic','cosine','closure'))
        else:assert r['input'] is not None and r['arithmetic'] is not None and r['closure']==0
counts=json.loads((E/'attribution/dominance.json').read_text())
for c in counts:
    rs=[r for r in parsed if all(r[k]==c[k] for k in ('case','method','dtype','metric')) and r['input'] is not None]
    assert c['paired']==len(rs)
    assert c['equal']==sum(r['arithmetic']==r['input'] for r in rs)
    assert c['arithmetic_larger']==sum(r['arithmetic']>r['input'] for r in rs)
medians=[]
for label in ('near-r0.001-e4','common-dyadic'):
    for method in ('qr','joseph'):
        rs=[r for r in parsed if r['case']==label and r['dtype']=='float32' and r['method']==method and r['metric']=='cov']
        medians.append(dict(case=label,method=method,steps=len(rs),**{k:statistics.median(r[k] for r in rs) for k in ('total','input','arithmetic')}))
old=json.loads(Path('docs/reviews/research-b-v1-evidence/source-manifest.json').read_text()); new=json.loads((E/'source-manifest.json').read_text())
a={x['path']:x['sha256'] for x in old['files']}; b={x['path']:x['sha256'] for x in new['files']}
unchanged=['sqrt_observer/core.py','sqrt_observer/reference.py','sqrt_observer/experiment.py','sqrt_observer/study.py','docs/design.md']
assert all(a[k]==b[k] for k in unchanged)
for f in ('verdicts.json','errors.png'):assert (E/'legacy-study'/f).read_bytes()==(Path('evidence/study')/f).read_bytes(),f
for root in (E/'legacy-study',Path('evidence/study')):
    with gzip.open(root/'steps.csv.gz','rb') as f:data=f.read()
    if root==E/'legacy-study':fresh=data
    else:assert fresh==data
saved=json.loads(Path('evidence/study/cases.json').read_text()); rerun=json.loads((E/'legacy-study/cases.json').read_text())
for a,b in zip(saved,rerun,strict=True):
    assert {k:v for k,v in a.items() if k!='cpu_ns'}=={k:v for k,v in b.items() if k!='cpu_ns'}
summary=dict(attribution_files_byte_identical=list(files),case_stored_bits_roundtrip=True,metric_rows=len(parsed),
 invalid_rows=sum(r['input'] is None for r in parsed),dominance_counts_recomputed=True,medians=medians,
 unchanged_core=unchanged,legacy_study_nontiming_fields_and_plot_identical=True)
(E/'replay-audit.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary,indent=2))
