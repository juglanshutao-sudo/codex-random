"""Run from the frozen Unwind Ledger root."""
from pathlib import Path
from subprocess import run
import sys, json, tempfile
def cli(*args,rc=0):
    r=run([sys.executable,'ledger.py',*args],capture_output=True)
    assert r.returncode==rc,(r.returncode,r.stderr,r.stdout)
    return json.loads(r.stdout)
out={}
for name,flags,expected,rc in [('hit',['--fail-at','read#2'],['hit'],0),('miss',['--fail-at','read#3'],['not-reached'],0),('mixed',['--fail-at','read#2','--fail-at','read#3'],['hit','not-reached'],0),('early',['--fail-at','read#1','--steps','2'],['budget-unobserved'],3)]:
    r=cli('run','examples/track.asm',*flags,rc=rc)
    assert [x['outcome'] for x in r['selectors']]==expected
    out[name]={'selectors':r['selectors'],'status':r['status'],'releases':r['releases']}
with tempfile.TemporaryDirectory() as root:
    asm=Path(root)/'twice.asm'; bytecode=Path(root)/'twice.ulb'
    asm.write_text('''.extern prep borrow Retry
slot ch
open ch
first:
call prep ch
done:
close ch
ret
retry:
drop
call prep ch
close ch
ret
.catch first done Retry retry
''')
    bytecode.write_text(json.dumps(cli('assemble',str(asm))))
    w=cli('witness',str(bytecode),rc=1)
    entry=w['witnesses'][0]; assert entry['outcome']=='replayed'
    argv=entry['replay']; r=cli(*argv[2:],rc=1)
    assert [s['exception'] for s in r['selectors']]==['Retry','Retry']
    assert r['releases']=={'1':0} and r['live']=={'ch':1} and r['reason']=='exception-leak'
    out['own_reopened_program']={'outcome':entry['outcome'],'selectors':r['selectors'],'live':r['live'],'releases':r['releases'],'endpoint':entry['endpoint'],'reason':r['reason']}
for sample,extra,expected in [('join',[],['replayed','replayed']),('conservative',[],['replayed','infeasible-path']),('retry-leak',['--steps','1'],['budget-unobserved'])]:
    r=cli('witness','examples/'+sample+'.asm',*extra,rc=1);values=[w['outcome'] for w in r['witnesses']]
    assert sorted(values)==sorted(expected),(sample,values)
    out[sample]=[dict((k,w[k]) for k in ('outcome','observed_frame','branch_conflict','step_budget') if k in w) for w in r['witnesses']]
print(json.dumps(out,indent=2))
