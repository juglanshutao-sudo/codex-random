import json, re, subprocess, sys
from collections import Counter
from pathlib import Path
root=Path(sys.argv[1])
sys.path[:0]=[str(root),str(root/'checks')]
from binder import record
from lesson import explain
import named_oracle as ref

def at(t, path):
    scope=[]
    for d in path:
        if d=='B':
            assert t[0]=='l'; scope.append(t[1]); t=t[2]
        else:
            assert t[0]=='a'; t=t[1 if d=='L' else 2]
    return t,scope

def index_fmt(t, scope, prec=0):
    if t[0]=='v':
        return '#'+str(scope[::-1].index(t[1])) if t[1] in scope else "'"+t[1]
    if t[0]=='l':
        s='λ.'+index_fmt(t[2],scope+[t[1]]); own=0
    else:
        s=index_fmt(t[1],scope,1)+' '+index_fmt(t[2],scope,2); own=1
    return '('+s+')' if own<prec else s

def leaves(t, p=''):
    if t[0]=='v': yield p
    elif t[0]=='l': yield from leaves(t[2],p+'B')
    else:
        yield from leaves(t[1],p+'L')
        yield from leaves(t[2],p+'R')

def addr(p):return '.'.join(['root',*p])
c=Counter()
cases=['λa b.(λx.λa.(x a) (λb.x (a b))) (λz.a (b (z v0)))',
       'λa.(λx.λx.x a) ((λu.u) d)', '(λx.λv0.x) v0',
       '(λx.x (λz.x)) ((λx.x) y)', '(λx.t) ((λf.f f) (λf.f f))',
       '(λx.x x) (λx.x x)', 'λx.y', '(λu.u) ((λv.v) ((λz.z) free))']
for src in cases:
  for mode in ('outer','inner'):
   for fuel in (0,3):
    frames=record(src,mode,fuel)['frames']
    for i,row in enumerate(frames):
        lines=list(explain(row))
        before=ref.read(row['term'])
        selected=ref.select(before,mode)
        assert row['selected']==(addr(selected) if selected is not None else None)
        if row['action']!='reduce':
            if selected is None: assert lines==['no redex in this frame']; c['normal']+=1
            else: assert lines==[f'pending redex at {addr(selected)}; no substitution performed']; c['pending']+=1
            continue
        red,env=at(before,selected)
        after=ref.read(frames[i+1]['term'])
        assert ref.equivalent(ref.rewrite(before,selected),after)
        expected=[]
        for rel in leaves(red[1][2]):
            source=selected+'LB'+rel
            dest=selected+rel
            leaf,sc=at(before,source)
            if leaf[1] not in sc: continue
            ix=sc[::-1].index(leaf[1]); crossed=rel.count('B')
            if ix<crossed: continue
            repl,newsc=at(after,dest)
            kind='replace' if ix==crossed else 'reindex'
            expected.append((kind,addr(source),str(ix),addr(dest),index_fmt(repl,newsc)))
        actual=[]
        for ln in lines:
            match=re.fullmatch(r'(replace|reindex)\s+(root(?:\.[BLR])*) #(\d+) → (root(?:\.[BLR])*) (.*?)\s+\|\s+(.+)',ln)
            if match:
                kind,p,ix,q,shown,note=match.groups()
                if kind=='replace':
                    assert int(re.search(r'crossed (\d+)',note)[1])==int(ix)
                actual.append((kind,p,ix,q,shown)); c[kind]+=1
        assert actual==expected,(src,mode,actual,expected)
        has_replacement=any(a[0]=='replace' for a in expected)
        assert any(l.startswith('discard') for l in lines) != has_replacement
        c['discard']+=not has_replacement; c['applied']+=1
print('Independent named-tree source/destination and rendered-index comparisons:',dict(c))
cli=[sys.executable,'-B',str(root/'binder.py'),'replay']
v1=Path('/workspace/review60/V1-P13/evidence/capture.json')
for step,act in [(0,'reduce'),(1,'normal_form')]:
    out=subprocess.check_output(cli+[str(v1),'--step',str(step),'--explain'],text=True)
    assert f'frame {step}  |  {act}  |  {step} β steps taken' in out
    assert 'complete trace  |  normal_form  |  1 β steps' in out
for old,new in [('"term":','"term":"wrong", "term":'),('"selected":','"selected":null, "selected":')]:
    tmp=Path(__file__).with_name('nested.json'); tmp.write_text(v1.read_text().replace(old,new,1))
    p=subprocess.run(cli+[str(tmp)],capture_output=True,text=True)
    assert p.returncode==2 and 'duplicate' in p.stderr and p.stdout==''
print('Original V1 archive reopens with separate frame and whole-trace statuses; both nested duplicate keys rejected.')
