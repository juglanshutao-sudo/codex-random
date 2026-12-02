"""Run from the frozen project; give the genuine V1 public-model JSON as sole argument."""
from pathlib import Path
from tempfile import TemporaryDirectory
import copy,json,sys,subprocess

def load(p):
    return json.loads(p.read_bytes())
def execute(*args):
    return subprocess.run([sys.executable,'-B',*args],capture_output=True)
with TemporaryDirectory() as td:
    tmp=Path(td)
    data=Path('examples/public-drive.json')
    old=Path(sys.argv[1])
    r=execute('trail.py','evaluate',data,old,tmp/'old')
    assert r.returncode==0 and len(load(tmp/'old')['traces'])==2
    injected=load(data)
    t=copy.deepcopy(injected['traces'][0])
    assert t['split']=='train'
    t.update(split='test',source='relabelled device import',id='changed-id')
    for p in t['points']:
        p['label']='s11'; p.pop('reference_xy_m',None)
    injected['traces'].append(t)
    bad=tmp/'bad';bad.write_text(json.dumps(injected))
    r=execute('trail.py','evaluate',bad,old,tmp/'invalid')
    assert r.returncode==2 and b'overlapping' in r.stderr and not (tmp/'invalid').exists()
    print('actual V1 public file compatible; training copy with all labels and source changed refused')
    dest=tmp/'results'
    assert execute('generalization.py',dest).returncode==0
    for p in dest.glob('*.json'):
        assert p.read_bytes()==(Path('evidence/v3')/p.name).read_bytes()
    summary=load(dest/'synthetic-summary.json')
    paths=['/'.join(t)+'/' for t in summary['train_route_edge_sequences']]
    for t in summary['held_out_edge_sequences']:
        for seq in [t,t[::-1]]:
            assert all('/'+'/'.join(seq)+'/' not in '/'+p for p in paths)
    print('seven byte-identical JSONs; six route sequences and their reversals absent from train')
    for regime in summary['regimes']:
        rows=load(dest/(regime['name']+'-traces.json'))['traces']
        es=[err for r in rows for err in r['errors']]
        model=sum(r['n'] for r in rows)-len(es)
        found=sum(e['queued'] for e in es)
        assert (model,found,len(es))==(regime['model_correct'],regime['errors_reviewed'],regime['model_errors'])
        print(regime['name'],len(rows),'model correct',model,'errors found/missed',found,len(es)-found)
