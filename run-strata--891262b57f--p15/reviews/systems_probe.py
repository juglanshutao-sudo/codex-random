"""Run from the pinned run-strata project root."""
import json, subprocess, pathlib, sys, tempfile, os, hashlib

if len(sys.argv)>1:
    sys.path.insert(0,str(pathlib.Path.cwd()))
    from strata import Store
    def crash(there):
        if there==sys.argv[2]: os._exit(77)
    with Store(sys.argv[1],fault=crash) as s:
        s.apply({"op":"compact","count":2})
    raise SystemExit("fault not reached")
tool=pathlib.Path.cwd()/'strata.py'
def call(db,*args):
    p=subprocess.run([sys.executable,'-B',str(tool),str(db),*args],capture_output=True,text=True)
    assert not p.returncode,p.stderr
    return json.loads(p.stdout)['results'][-1]['result']
def probe_layout(db):
    m=json.loads((db/'MANIFEST').read_bytes())['data'];runs=m['runs']
    assert {r['file'] for r in runs}=={f.name for f in db.glob('table-*.jsonl')}
    rows=[]
    for r in runs:
        raw=(db/r['file']).read_bytes();assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']
        records=[json.loads(v) for v in raw.splitlines()]; keys=[v[0] for v in records]
        assert keys==sorted(set(keys)) and (keys[0],keys[-1],len(keys))==(r['min'],r['max'],r['count'])
        rows.append(records)
    return rows
with tempfile.TemporaryDirectory() as root:
    for at in ['compact.table','compact.manifest','compact.retired']:
        db=pathlib.Path(root)/at
        call(db,'--fan-in','8','put','x','old');call(db,'put','a','first');call(db,'flush')
        call(db,'put','b','edge');call(db,'flush')
        call(db,'delete','x');call(db,'put','c','edge');call(db,'flush')
        call(db,'put','m','wal'); assert (db/'WAL').stat().st_size
        p=subprocess.run([sys.executable,'-B',__file__,str(db),at]);assert p.returncode==77
        assert call(db,'scan')==[['a','first'],['b','edge'],['c','edge'],['m','wal']]
        before=probe_layout(db)
        if at=='compact.table':call(db,'compact','--count','2')
        partial=probe_layout(db)
        assert ['x',4,None] in partial[0] and ['x',1,'old'] in partial[-1]
        assert call(db,'get','x') is None
        call(db,'compact')
        after=probe_layout(db)
        assert len(after)==1 and all(r[0]!='x' for r in after[0])
        assert call(db,'scan','--start','b','--end','m')==[['b','edge'],['c','edge']]
        assert call(db,'put','x','reborn')==7 and call(db,'get','x')=='reborn'
        print(at,'exit=77 recovered_tables=',len(before),'partial=',[len(r) for r in partial],'bottom=',[len(r) for r in after], 'next_sequence=7')
    db=pathlib.Path(root)/'sample'
    call(db,'--flush-keys','8','--fan-in','6','replay','sample.jsonl')
    got=call(db,'scan')
    print('sample scan',got,'rows',probe_layout(db))
