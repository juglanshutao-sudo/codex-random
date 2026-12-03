"""Independent end-to-end check of a denominator policy switch."""
import csv, io, json, shutil, subprocess, sys, tempfile
from pathlib import Path
root=Path(sys.argv[1])
def call(*args):
    q=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=root,capture_output=True,text=True)
    return q.returncode,q.stdout,q.stderr
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp); f=tmp/'records';shutil.copytree(root/'examples/core',f)
    def alter(filename,fn):
        p=f/filename; lines=p.read_text().splitlines();p.write_text('\n'.join([lines[0],*fn(lines[1:])])+'\n')
    # Remove an unobserved included taxon and add an observed excluded taxon at the same time.
    alter('preparations.csv',reversed); alter('batches.csv',reversed)
    alt=f/'with-sedges.csv'
    alter('with-sedges.csv',lambda rows: [x.replace('Betula,1,','Betula,0,') for x in reversed(rows)])
    code,raw,err=call('compare_sums.py',f,alt); assert code==0,err
    rows=list(csv.DictReader(io.StringIO(raw)))
    for prep,old,new,pct,stat,miss in [('A','200','150','66.6666666666667','ok',''),('E','','10','80','ok','Betula')]:
        row=next(x for x in rows if x['taxon']=='Pinus' and x['prep']==prep)
        print(prep,row)
        assert (row['old_sum'],row['new_sum'],row['new_percent'],row['new_status'],row['unknown_changed_counts'])==(old,new,pct,stat,miss)
        assert (row['added_taxa'],row['removed_taxa'])==('Cyperaceae','Betula')
    assert call('pollen.py','export',f,tmp/'a')[0]==0
    assert call('pollen.py','export',f,tmp/'b','--policy',alt)[0]==0
    for prep in 'AE':
        def trace(k):
            return json.loads(call('pollen.py','trace',tmp/k/'inputs',prep,'Pinus')[1])
        old,new=trace('a'),trace('b')
        print('Reopened',prep,'concentration',old['profile'][1]['value'],new['profile'][1]['value'])
        assert old['profile'][1]==new['profile'][1]
        if prep=='A':
            assert (new['preparation_row'],new['batch_row'])==('preparations.csv:6','batches.csv:3')
            assert next(v for v in new['scopes'][0]['counts'] if v['taxon']=='Pinus')['policy_row']=='policy.csv:4'
            print('A source rows after reversing tables:',new['preparation_row'],new['batch_row'],'policy.csv:4')
    alt.write_text(alt.read_text()+'Unobserved,0,test only\n')
    rc,out,err=call('compare_sums.py',f,alt);print('Mismatched taxon declarations:',rc,err.strip().splitlines()[-1]);assert rc==2 and not out
