import tempfile
from pathlib import Path
import json,subprocess,sys,time
from fractions import Fraction
def cli(*a):
    return subprocess.run([sys.executable,'component_count.py',*a],text=True,capture_output=True)
def fib(n):
    a,b=0,1
    for _ in range(n): a,b=b,a+b
    return a
work = tempfile.TemporaryDirectory()
root = Path(work.name); p=root/'paths.cnf'; report=root/'result.json'
for n,k in [(1,3),(8,2),(25,3)]:
    clauses=[(-v,-v-1) for group in range(k) for v in range(group*n+1,(group+1)*n)]
    clauses+=[(n*k+1,),(-n*k-1,n*k+2),(n*k+2,n*k+3),(n*k+3,-n*k-3)]
    data=f'p cnf {n*k+4} {len(clauses)}\n'+''.join(' '.join(map(str,(*c,0)))+'\n' for c in clauses)
    p.write_text(data)
    expected=fib(n+2)**k*4
    assert cli('count',str(p),'-o',str(report)).returncode==0
    checked=cli('check',str(p),str(report))
    assert checked.returncode==0 and int(json.loads(checked.stdout)['models'])==expected
    print(f'{n} vertices * {k} disjoint paths, unit chain + two free variables: {expected}')
old=report.read_bytes()
res=cli('count',str(p),'-o',str(report),'--max-nodes','2')
assert res.returncode==2 and report.read_bytes()==old
obj=json.loads(old)
product=next(o for o in obj['nodes'] if o['op']=='product')
product['factors'][0]['child']=product['factors'][1]['child']
report.write_text(json.dumps(obj))
res=cli('check',str(p),str(report))
assert res.returncode==2
print('cross-context child substitution rejected:',res.stderr.strip())
for n in (300,600,1200):
    p.write_text(f'p cnf {n} {n}\n'+''.join(f'{i} 0\n' for i in range(1,n+1)))
    t=time.perf_counter()
    assert cli('count',str(p),'-o',str(report)).returncode==0
    print(f'{n} independent unit clauses, no decisions, seconds={time.perf_counter()-t:.3f}')
