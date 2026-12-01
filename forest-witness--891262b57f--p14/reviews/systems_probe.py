import json,sys,subprocess,pathlib,math
import tempfile
d=pathlib.Path.cwd()
tmp=tempfile.TemporaryDirectory()
home=pathlib.Path(tmp.name)
ref=lambda n:{'ref':n}
rules=[['S',[ref('S'),ref('S'),ref('S')]],['S',[ref('U')]],['S',[ref('V')]],['U',['x']],['V',['x']]]
g=home/'ternary.json';g.write_text(json.dumps({'start':'S','rules':rules}))
def run(*args):return subprocess.run([sys.executable,'-B',str(d/'witness.py'),str(g),*args],capture_output=True,text=True)
def check(rows,i=0):
 row=rows[i];a,b=row['span']
 if 'token' in row:assert row['token']=='x' and b==a+1;return row['token'],a,b
 lhs,rhs=rules[row['rule']];assert lhs==row['symbol'] and len(rhs)==len(row['children']); offset=a
 for child,sym in zip(row['children'],rhs):
  actual,start,end=check(rows,child);assert actual==(sym if isinstance(sym,str) else sym['ref']) and start==offset;offset=end
 assert offset==b;return lhs,a,b
for n in range(19):
 r=run('--forest',*(['x']*n));j=json.loads(r.stdout)
 k=(n-1)//2
 want=0 if not n%2 else math.comb(3*k,k)//(2*k+1)*(2**n)
 assert j['parse_count']==want and r.returncode==int(want==0),(n,j['parse_count'],want)
 for w in j['witnesses']:assert check(w)==('S',0,n)
 if want>1:assert j['witnesses'][0]!=j['witnesses'][1]
 if n==17:print(n,want,j['forest_nodes'],j['packed_families'])
print('19/19 counts & status matched ternary Fuss-Catalan with two leaf derivations; all witnesses valid')
r=run('--json','x','q');print(r.returncode,json.loads(r.stdout)['failure'])
r=run('--json',*(['x']*129));print(r.returncode,r.stderr.strip());assert r.returncode==2
if (d/'discover.py').exists():
    from collections import Counter
    from itertools import product
    rule2=[['S',[ref('H'),ref('A'),'!']],['H',['y']],['H',['x']],
           ['A',[ref('T'),ref('A')]],['A',[ref('A'),ref('T')]],['A',[ref('T')]],['T',['r']],['T',['q']]]
    g2=home/'search.json';g2.write_text(json.dumps({'start':'S','rules':rule2}))
    def search(limit,length=4):
        r=subprocess.run([sys.executable,'-B',str(d/'discover.py'),str(g2),'--max-length',str(length),'--limit',str(limit)],capture_output=True,text=True)
        return r.returncode,json.loads(r.stdout)
    forms=[[ref('S')]]; counts=Counter()
    while forms:
        form=forms.pop()
        if len(form)>4:continue
        ix=next((i for i,v in enumerate(form) if isinstance(v,dict)),None)
        if ix is None:counts[tuple(form)]+=1;continue
        forms.extend(form[:ix]+rhs+form[ix+1:] for lhs,rhs in rule2 if lhs==form[ix]['ref'])
    words=sorted((w for w,n in counts.items() if n>1),key=lambda w:(len(w),w))
    status,answer=search(1000);manual=words[0]
    assert status==0 and tuple(answer['tokens'])==manual and answer['shortest_length']==len(manual)
    assert answer['ambiguity_free_through']==len(manual)-1 and answer['analysis']['parse_count']==counts[manual]
    assert answer['analysis']['divergence']['symbol']=='A'
    n=answer['examined'];status,bound=search(n-1)
    assert status==3 and bound['status']=='budget_exhausted' and tuple(bound['next_unchecked'])==manual
    assert search(n)[1]['status']=='found' and search(1000,3)[1]['status']=='length_bound'
    print('V3 exhaustive derivations',len(counts),'accepted words,',len(words),'ambiguous; shortest',manual,'count',counts[manual],'examined',n,'local disagreement A; exact budget boundary verified')
