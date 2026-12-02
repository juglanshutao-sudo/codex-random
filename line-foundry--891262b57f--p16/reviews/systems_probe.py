"""Run from the pinned line-foundry project root."""
from fractions import Fraction as F
from itertools import product
import random, re, json, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from foundry import compose,Policy
soft='\u00ad'; nbsp='\u00a0'
def cuts(s):
    result=[]
    for m in re.finditer(' +|'+soft,s):
        a,b=m.span()
        if m[0]==soft: result.append((a,b,'soft'))
        elif a and b<len(s) and nbsp!=s[a-1] and nbsp!=s[b]: result.append((a,b,'space'))
    return result
def attempt(s,points,width,fees):
    result=[]; start=0; old=None; total=0
    for a,b,kind in points+[(len(s),len(s),'end')]:
        body=s[start:a];ink=body.replace(soft,'')+('-' if kind=='soft' else '')
        elastic=[i for i,c in enumerate(s) if start<=i<a and c==' ' and i>=len(s)-len(s.lstrip(' ')) and i<len(s.rstrip(' '))]
        n=len(elastic)
        slack=4*(width-len(ink))
        if slack < -2*n:return
        terminal=kind=='end'
        adjust=slack if slack<0 else (0 if terminal else min(slack,4*n))
        ratio=F(adjust,(2 if adjust<0 else 4)*n) if adjust else F(0)
        margin=slack-adjust
        fitness=3 if margin and not terminal else (0 if ratio < -F(1,2) else 2 if ratio>F(1,2) else 1)
        cost=10+int(80*abs(ratio)**3+F(1,2))+(0 if terminal else 3*margin**2)
        if kind=='soft':cost+=fees[0]+(fees[1] if old and old[0]=='soft' else 0)
        if old and not terminal and abs(fitness-old[1])>1:cost+=fees[2]
        old=(kind,fitness); total+=cost
        result.append((start,b,ink,kind,elastic,4*len(ink),adjust,margin,fitness,cost))
        start=b
    return total,result
def compare(s,width,fees):
    cs=cuts(s); best=None; bestspans=set()
    for use in product((0,1),repeat=len(cs)):
        r=attempt(s,[p for p,u in zip(cs,use) if u],width,fees)
        if not r:continue
        value,rows=r;spans=tuple(row[1] for row in rows)
        if best is None or value<best:best=value;bestspans={spans}
        elif best==value:bestspans.add(spans)
    got=compose(s,Policy(width,*fees))
    opt=got['optimal']
    assert (opt.get('total_cost'),opt['status'])==(best,'infeasible' if best is None else 'ok')
    if best is None:return 0,0
    assert tuple(r['span'][1] for r in opt['lines']) in bestspans
    for name in ('optimal','greedy'):
        obj=got[name]
        if obj['status']!='ok':continue
        lines=obj['lines']
        assert ''.join(l['source'] for l in lines)==s
        m={p[1]:p for p in cs}
        val,expected=attempt(s,[m[l['span'][1]] for l in lines[:-1]],width,fees)
        assert obj['total_cost']==val
        for l,(a,b,ink,kind,offs,n,adjust,margin,fit,cost) in zip(lines,expected,strict=True):
            assert (l['span'],l['preview'],l['break'],l['glue_offsets'],l['natural_quarters'],l['adjustment_quarters'],l['right_margin_quarters'],l['fitness'],l['line_cost'])==([a,b],ink,kind,offs,n,adjust,margin,fit,cost)
            assert l['each_glue_quarters']==(str(F(4)+F(adjust,len(offs))) if offs else None)
    return 1,int(len(bestspans)>1)
rng=random.Random(328013)
valid=ties=0
for _ in range(480):
    words=[rng.choice(['x','YYY','k'+soft+'ee','v'+nbsp+'v','t'+soft+'t'+soft+'t']) for i in range(rng.randint(2,5))]
    s=rng.choice(['','  '])+words[0]+''.join(rng.choice([' ','  ',' '+nbsp+' '])+w for w in words[1:])+rng.choice(['',' '])
    good,tied=compare(s,rng.randint(3,14),tuple(rng.choice((0,23,45,100)) for _ in range(3)))
    valid+=good;ties+=tied
def cli(s,w):return subprocess.run([sys.executable,'-B','foundry.py','-','--width',str(w),'--json'],input=s,capture_output=True)
inp=('x'+soft+'xx bb'+nbsp+'ccc\r\n\n  t o!\n').encode()
p=cli(inp,9);assert p.returncode==0;rep=json.loads(p.stdout)
for name in ('optimal','greedy'):assert ''.join(l['source'] for l in rep[name]['lines']).encode()==inp
print('480 exhaustive cases',valid,'feasible',480-valid,'infeasible',ties,'tied; both emitted layouts reconstructed/scored')
print('CLI CRLF+blank+soft/NBSP roundtrip',len(inp),'bytes, costs',rep['optimal']['total_cost'],rep['greedy']['total_cost'])
p=cli(b'notab\t',6);assert p.returncode==2;print(p.returncode,p.stderr.decode().strip())
p=cli(('a'+nbsp+'b').encode(),2);assert p.returncode==1;print(p.returncode,json.loads(p.stdout)['optimal'])
if Path('frontier_experiment.py').exists():
    def all_layouts(text,width,fees):
        starts=[];origin=0
        for m in re.finditer(r'\r\n|\n',text):
            starts.append((text[origin:m.start()],m[0],origin));origin=m.end()
        if origin<len(text):starts.append((text[origin:],'',origin))
        opts=[]
        for segment,ending,begin in starts:
            point=cuts(segment);local=[]
            for subset in product((0,1),repeat=len(point)):
                r=attempt(segment,[p for p,u in zip(point,subset) if u],width,fees)
                if r is None:continue
                cost,rows=r
                ends=[begin+row[1] for row in rows];ends[-1]+=len(ending)
                local.append((cost,tuple(ends)))
            opts.append(local)
        records={}
        for parts in product(*opts):
            endpoints=sum((w[1] for w in parts),())
            total=sum(w[0] for w in parts)
            records.setdefault(len(endpoints),[]).append((total,endpoints))
        return {n:(min(v for v,_ in seq),{e for v,e in seq if v==min(c for c,_ in seq)}) for n,seq in records.items()}
    rng=random.Random(328014);bench=['','\n','\r\n\n','a'+nbsp+'b','a b c\r\n\nx  uv'+soft+'wx\n']
    for _ in range(65):
        source=''
        for n in range(rng.randrange(1,4)):
            if n:source+=rng.choice(['\n','\r\n'])
            source+=' '.join(rng.choice(['a','zz','b'+soft+'c','m'+nbsp+'m']) for _ in range(rng.randint(0,4)))
        bench.append(source)
    answer_count=bad_width=0
    for s in bench:
        w=rng.randrange(2,8);fee=(23,31,27)
        ground=all_layouts(s,w,fee)
        data=compose(s,Policy(w,*fee),frontier=True)['frontier']
        assert {r['lines']:r['minimum_cost'] for r in data}=={n:p[0] for n,p in ground.items()}
        for n,(c,ends) in ground.items():
            exact=compose(s,Policy(w,*fee),exact_lines=n)['exact']
            assert exact['total_cost']==c and len(exact['lines'])==n and tuple(l['span'][1] for l in exact['lines']) in ends
            assert ''.join(l['source'] for l in exact['lines'])==s
        no=compose(s,Policy(w,*fee),exact_lines=max(ground,default=0)+1)['exact']
        assert no['reason']==('line_count_unreachable' if ground else 'width_infeasible')
        answer_count+=len(ground);bad_width+=not ground
    print('V3 exact per-count floors and witnesses:',len(bench),'documents',answer_count,'reachable counts',bad_width,'width-infeasible')
    import xml.etree.ElementTree as ET
    args=[sys.executable,'-B','foundry.py','examples/press-note.txt','--width','18','--json','--lines']
    p=subprocess.run(args+['13'],capture_output=True,check=True);layout=json.loads(p.stdout)
    xml=ET.fromstring(subprocess.check_output([sys.executable,'-B','proof.py','-','--layout','exact'],input=p.stdout))
    groups=xml.findall('{*}g')
    assert len(groups)==13
    for line,g in zip(layout['exact']['lines'],groups,strict=True):
        assert g.get('data-span')==':'.join(map(str,line['span']))
        for node in g:
            if node.get('data-source') is None:continue
            i=int(node.get('data-source'));lo,hi=line['span'];assert lo<=i<hi
            assert abs(float(node.attrib['x'])-(26+3*float(F(node.get('data-x-quarters')))))<1e-5
    p=subprocess.run(args+['11'],capture_output=True)
    assert p.returncode==1 and json.loads(p.stdout)['exact']['reason']=='line_count_unreachable'
    print('13-line emitted SVG groups',len(groups),'cost',layout['exact']['total_cost'],'unreachable=11 with exit',p.returncode)
