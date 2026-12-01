"""Run in a frozen project's directory. All product calls are new processes."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

def call(*args, payload=None, rc=0):
    p = subprocess.run([sys.executable, '-B','branch_array.py',*map(str,args)],input=json.dumps(payload) if payload is not None else None,capture_output=True,text=True)
    assert p.returncode == rc, (args,p.stderr,p.stdout)
    return json.loads(p.stdout if rc == 0 else p.stderr)

def edit(name,parent,changes):
    return dict(op='edit',id=name,parent=parent,changes=changes)

def merge(name,base,left,right,resolve):
    return dict(op='merge',id=name,base=base,left=left,right=right,resolve=resolve)

with tempfile.TemporaryDirectory() as tmp:
    db = Path(tmp)/'档案 #1.db'
    other = Path(tmp)/'reopen.db'
    initial = dict(op='init',id='O',values=[0,1,2,3,4])
    a = edit('A','O',[[0,8],[1,8],[3,9],[4,8]])
    b = edit('B','O',[[0,5],[1,6],[3,9],[4,7]])
    call('import',db,'-',payload=[initial,a,b])
    preview = call('preview',db,'O','A','B')
    assert [(x['start'],x['stop']) for x in preview['conflicts']] == [(0,2),(4,5)]
    print('preview', preview)
    failed = call('import',db,'-',payload=[edit('orphan','A',[]),merge('M','O','A','B',[[0,100]])],rc=3)
    assert [x['id'] for x in call('graph',db)] == ['O','A','B']
    print('batch rollback', failed, 'remaining O,A,B')
    m1 = merge('M1','O','A','B',[[0,8],[1,6],[4,7]])
    m2 = merge('M2','O','B','A',[[0,5],[1,8],[4,8]])
    call('import',db,'-',payload=[m1,m2])
    assert call('bases',db,'M1','M2') == ['A','B']
    for base,expected in [('A',[5,6,2,9,7]),('B',[8,8,2,9,8])]:
        event = merge('final'+base,base,'M1','M2',[])
        call('apply',db,json.dumps(event))
        assert call('show',db,'final'+base) == expected
        print('base',base,'merged',expected)
    assert 'candidates' in call('preview',db,'O','M1','M2',rc=2)['error']
    journal = call('export',db)
    call('import',other,'-',payload=journal)
    assert call('graph',db)==call('graph',other) and call('export',other)==journal
    for e in journal:
        assert call('show',db,e['id']) == call('show',other,e['id'])
    print('new DB replay',len(journal),'versions and all parent edges agree')
