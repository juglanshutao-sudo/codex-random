"""Independent native regression of virtual dispatch and saved ledger. Run from project root."""
from abc import ABCMeta
import functools
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

def run(*args):
    p=subprocess.run([sys.executable,'-B','ledger.py',*map(str,args)],capture_output=True,text=True)
    return p.returncode,p.stdout,p.stderr

def manifests():
    bases={'A':[],'B':[],'C':['B','A'],'D':['A'],'F':['B'],'G':[],'Q':['G','C']}
    types=[{'name':k,'abc':True,'bases':v} for k,v in bases.items()]
    events=[{'kind':'register','key':k,'impl':k,'source':'reader'} for k in ['D','F']]
    old=dict(types=types,events=events,queries=['G','Q','D','A'])
    new=dict(types=types,events=events+[{'kind':'virtual','class':'G','abc':k,'source':'loader'} for k in ['D','F']],queries=old['queries'])
    return old,new
def main():
    class A(metaclass=ABCMeta):pass
    class B(metaclass=ABCMeta):pass
    class C(B,A):pass
    class D(A):pass
    class F(B):pass
    class G(metaclass=ABCMeta):pass
    class Q(G,C):pass
    @functools.singledispatch
    def work(_):return 'default'
    @work.register(D)
    def d(_):return 'D'
    @work.register(F)
    def f(_):return 'F'
    assert work(Q())=='default'
    D.register(G);F.register(G)
    try:work(Q())
    except RuntimeError as error:print('native Q:',str(error));assert str(error)=='Inconsistent hierarchy'
    else:raise AssertionError('expected Q resolution failure')
    try:print('native G:',work(G()))
    except RuntimeError as error: assert str(error).startswith('Ambiguous dispatch:');print('native G: ambiguity')
    assert work(D())=='D' and work(A())=='default'
    with TemporaryDirectory() as tmp:
        p=Path(tmp);l,r=manifests()
        old,new,report=p/'old',p/'new',p/'ledger.json'
        old.write_text(json.dumps(l));new.write_text(json.dumps(r))
        rc,stdout,stderr=run('diff',old,new,'-o',report)
        print('tool exit',rc,'report exists',report.exists(),'error tail',stderr.splitlines()[-1:] or [])
        if report.exists():
            j=json.loads(report.read_text());print('reopened outcomes',{k:v['outcome'] for k,v in j['after']['queries'].items()})
            for name in l['queries']:
                result=run('show',report,'--type',name)
                assert result[0]==0
if __name__=='__main__':main()
