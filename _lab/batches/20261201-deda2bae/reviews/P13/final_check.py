import json,subprocess,sys,tempfile
from pathlib import Path
def cli(*args,payload=None,rc=0):
    p=subprocess.run([sys.executable,'-B','branch_array.py',*map(str,args)],input=json.dumps(payload),text=True,capture_output=True)
    assert p.returncode==rc,(p.stdout,p.stderr)
    return json.loads(p.stdout if rc==0 else p.stderr)
def edit(i,parent,changes):
    return dict(op='edit',id=i,parent=parent,changes=changes)
with tempfile.TemporaryDirectory() as t:
    data=Path(t)/'old.db'
    copy=Path(t)/'reopened.db'
    n=257
    orig=list(range(n)); dense=[-k-1 for k in orig]
    updates=list(map(list,enumerate(dense)))
    events=[dict(op='init',id='O',values=orig),edit('A','O',updates),edit('B','O',list(reversed(updates))),edit('C','B',[[0,50],[128,51],[129,52],[256,53]])]
    cli('import',data,'-',payload=events)
    queries=[['diff','O','A'],['diff','A','B'],['diff','A','C'],['explain','C',129]]
    def batch(db):return cli('batch',db,'-',payload=queries)
    first=batch(data)
    assert first['replayed_events']==4 and first['snapshot_last']=='C'
    a,b,c,x=first['results']
    assert a['visits']==2*n-1 and a['ranges']==[dict(start=0,stop=n,before=orig,after=dense)]
    assert b['visits']==1 and b['ranges']==[]
    assert [(s['start'],s['stop'],s['after']) for s in c['ranges']]==[(0,1,[50]),(128,130,[51,52]),(256,257,[53])]
    assert x['outcome']=='changed' and x['sources']['parent']==dict(version='B',value=-130)
    print('257-cell dense,independently rebuilt,sparse visits',a['visits'],b['visits'],c['visits'],'sparse ranges',[(s['start'],s['stop']) for s in c['ranges']])
    cli('import',copy,'-',payload=cli('export',data))
    assert batch(copy)==first
    assert cli('batch',copy,'-',payload=[['show','C'],['show','missing']],rc=2)['error'].startswith('query 2')
    cli('apply',copy,json.dumps(edit('D','C',[[129,129]])))
    last=batch(copy)
    assert last['replayed_events']==5 and last['snapshot_last']=='D' and last['results']==first['results']
    assert batch(data)==first
    print('same full batch after reopen; next snapshot sees D/5, original C/4; invalid query indexed as #2')
