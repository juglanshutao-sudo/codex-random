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
# A checksum-valid stale count simulates an inconsistent MANIFEST writer.
import shutil
def overwrite_count(path):
    manifest=path/'MANIFEST'
    frame=json.loads(manifest.read_bytes());frame['data']['runs'][0]['count']+=1
    canonical=lambda o:json.dumps(o,ensure_ascii=True,separators=(',',':'),sort_keys=True).encode('ascii')
    frame['sha256']=hashlib.sha256(canonical(frame['data'])).hexdigest()
    manifest.write_bytes(canonical(frame)+b'\n')
with tempfile.TemporaryDirectory() as work:
    work=pathlib.Path(work);db=work/'bad'
    shutil.copytree('evidence/example.db',db);overwrite_count(db)
    r=subprocess.run([sys.executable,'-B',str(tool),str(db),'inspect'],capture_output=True,text=True)
    release=(pathlib.Path.cwd()/'compare_index.py').exists()
    print('same re-signed wrong row count, inspect exit',r.returncode,r.stderr.strip())
    assert r.returncode==(2 if release else 0)
    if release:
        db=work/'legacy';shutil.copytree('evidence/example.db',db)
        (db/'WAL').write_bytes(b'half')
        (db/'.table-next').write_bytes(b'orphan')
        snapshot=lambda:{p.name:p.read_bytes() for p in db.iterdir()}
        before=snapshot()
        aud=json.loads(subprocess.check_output([sys.executable,'-B',str(tool),str(db),'verify']))
        assert (aud['verified_tables'],aud['verified_rows'],aud['incomplete_tail_bytes'],aud['orphan_files'])==(2,5,4,['.table-next'])
        assert snapshot()==before
        assert call(db,'scan')==[['beta','new'],['omega','v2'],['theta','stable']]
        assert not (db/'.table-next').exists() and not (db/'WAL').read_bytes()
        call(db,'put','alpha','reborn');call(db,'flush')
        runs=call(db,'inspect')['runs'];assert ['anchors' in t for t in runs]==[True,False,False]
        assert call(db,'get','alpha')=='reborn'
        print('legacy audit',aud,'mixed old/new table descriptors',len(runs))
        db=work/'indexed'
        ops=[{'op':'put','key':f'k{i:03}','value':'星'*(1+i%11)} for i in range(77)]+[{'op':'flush'}]
        tr=work/'trace';tr.write_text(''.join(json.dumps(x)+'\n' for x in ops))
        call(db,'--flush-keys','100','replay',str(tr))
        table=call(db,'inspect')['runs'][0]
        disk=(db/table['file']).read_bytes().splitlines(keepends=True)
        expected=[[json.loads(disk[i])[0],sum(map(len,disk[:i]))] for i in range(0,77,16)]
        assert table['anchors']==expected
        for suffix,begin,end in [(['get','k070'],64,71),(['get','k070z'],64,72),(['scan','--start','k070','--end','k072'],64,74)]:
            totals=[]
            for mode,first in [([],begin),(['--linear'],0)]:
                data=json.loads(subprocess.check_output([sys.executable,'-B',str(tool),str(db),*mode,*suffix]))
                met=data['metrics']
                assert met['query_bytes']==sum(map(len,disk[first:end]))
                assert met['records_read']==end-first and met['offset_seeks']==int(first>0)
                totals.append((data['results'][0]['result'],met['query_bytes']))
            assert totals[0][0]==totals[1][0]
            print('real-byte control',suffix,'indexed/linear',totals[0][1],totals[1][1])
