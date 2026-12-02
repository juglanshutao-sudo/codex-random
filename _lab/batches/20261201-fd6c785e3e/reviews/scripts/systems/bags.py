"""Independent bag arithmetic and input/output-range controls for product CLI."""
import json, sqlite3, sys, subprocess
from pathlib import Path
p = Path(sys.argv[1]).resolve()/'bagledger.py'
def run(tables,query,*args):
    return subprocess.run([sys.executable,str(p),'-','--json',*args],input=json.dumps(dict(tables=tables,queries={'q':query})),capture_output=True,text=True)
def scan(name):
    return {'op':'scan','table':name}
def grouped(col,pairs):
    return {'schema':[[col,'text']],'groups':[{'row':[v],'count':n} for v,n in pairs]}
def join():
    return {'op':'join','left':scan('L'),'right':scan('R'),'on':[['a','b']]}
tables={'L':grouped('a',[('橙',3),('桃',2)]),'R':grouped('b',[('橙',2),('桃',4)])}
q={'op':'project','input':join(),'columns':[]}
a=run(tables,q,'--why','[]','--why-limit','1'); assert a.returncode==0,a.stderr
res=json.loads(a.stdout)
con=sqlite3.connect(':memory:')
for name,col in [('L','a'),('R','b')]:
    con.execute(f'create table {name} ({col} text)')
    con.executemany(f'insert into {name} values (?)',[(g['row'][0],) for g in tables[name]['groups'] for _ in range(g['count'])])
n=con.execute('select count(*) from L join R on L.a=R.b').fetchone()[0]
print('P16 SQL physical count',n,'empty projection',res['groups'],'witness',res['why'])
big=10**2400
t={'L':grouped('a',[('x',big)]),'R':grouped('b',[('x',big)])}
a=run(t,join()); print('P16 two 2401-digit legal input counts -> 4801-digit product; exit',a.returncode,'outputBytes',len(a.stdout),'stderr',a.stderr.strip())
