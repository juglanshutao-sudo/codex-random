from pathlib import Path
import sys, itertools, json, subprocess, tempfile, struct, random, hashlib
out=Path(__file__).parent
root=Path.cwd()
sys.path.insert(0,str(root))
from census import minimum_cover
# Dynamic program over completed unions, retain the best size and tie for
# each. Does not use branch-and-bound, pruning, greedy seeds or solver replay.
def dp(masks):
    states={0:()}
    for idx,mask in enumerate(masks):
        for old,subset in list(states.items()):
            new=old|mask; ext=subset+(idx,); keep=states.get(new)
            if keep is None or (len(ext),ext)<(len(keep),keep): states[new]=ext
    allbits=0
    for m in masks: allbits|=m
    return states[allbits]
rng=random.Random(17513); nchecks=0
for _ in range(520):
    n=rng.randrange(1,18); k=rng.randrange(1,12)
    masks=[rng.randrange(1<<k) for i in range(n)]
    optimum=dp(masks)
    for budget in (0,1,7,200,1000000):
        indices,proof=minimum_cover(masks,budget)
        assert proof['lower_bound']<=len(optimum)<=proof['upper_bound']==len(indices)
        assert proof['nodes_visited']<=budget
        if proof['status']=='optimal': assert tuple(indices)==optimum and proof['tie_resolved']
        else: assert not proof['tie_resolved']
        cover=0; total=0
        for i in indices: cover |= masks[i]
        for mask in masks: total|=mask
        assert cover==total
        nchecks+=1
print('Independent union-DP oracle, seed 17513:',nchecks,'optimality/tie/budget/feasibility checks.')
# Read binary sfnt records directly. For format 4, decode offset-array mapped
# segments; for format 12, read sequential (start,end,glyph) groups. No
# project font mapper or fontTools code is used for independent evidence.
def raw_cmap(path,points):
    data=Path(path).read_bytes()
    u16=lambda off:struct.unpack_from('>H',data,off)[0]
    u32=lambda off:struct.unpack_from('>I',data,off)[0]
    tables={data[12+16*i:16+16*i]:u32(20+16*i) for i in range(u16(4))}
    off=tables.get(b'cmap')
    if off is None: return None,{},hashlib.sha256(data).hexdigest()
    subs={}
    for i in range(u16(off+2)):
        j=off+4+i*8
        subs[(u16(j),u16(j+2))]=off+u32(j+4)
    selected=next((p for p in [(3,10),(0,6),(0,4),(3,1),(0,3),(0,2),(0,1),(0,0)] if p in subs),None)
    result={}
    if selected:
        base=subs[selected];fmt=u16(base)
        for cp in points:
            glyph=0
            if fmt==12:
                for i in range(u32(base+12)):
                    s,e,g=struct.unpack_from('>III',data,base+16+12*i)
                    if s<=cp<=e:
                        glyph=cp-s+g;break
            elif fmt==4:
                n=u16(base+6)//2
                for i in range(n):
                    j=base+14+2*i; end=u16(j); start=u16(j+2*n+2)
                    if start<=cp<=end:
                        delta=u16(j+4*n+2); raddr=j+6*n+2; ro=u16(raddr)
                        if ro:
                            g=u16(raddr+ro+2*(cp-start)); glyph=(g+delta)%65536 if g else 0
                        else:glyph=(cp+delta)%65536
                        break
            else: raise ValueError(('unexpected fixture format',fmt))
            if glyph:result[cp]=glyph
    return (dict(platform=selected[0],encoding=selected[1],format=fmt) if selected else None),result,hashlib.sha256(data).hexdigest()
def cli(*args,expect=0):
    r=subprocess.run([sys.executable,'-B','typecase.py',*map(str,args)],capture_output=True,text=True)
    assert r.returncode==expect,(args,r.returncode,r.stdout,r.stderr)
    if expect: assert 'Traceback' not in r.stderr;return r.stderr.strip()
    return json.loads(r.stdout) if r.stdout else {}
def fontargs(paths):
    return [a for n,p in paths.items() for a in ('--font',n+'='+str(p))]
def actual(text,paths,nodes=100000):
    points=sorted(set(map(ord,text))); sorted_ids=sorted(paths)
    mappings={n:raw_cmap(paths[n],points) for n in sorted_ids}
    masks=[sum(1<<i for i,cp in enumerate(points) if cp in mappings[n][1]) for n in sorted_ids]
    opt=[sorted_ids[i] for i in dp(masks)]
    report=cli('solve','--text',text,*fontargs(paths),'--nodes',nodes)
    targets=set(points)
    resolved={p for n in sorted_ids for p in mappings[n][1]}
    assert report['unresolved']==[f'U+{p:04X}' for p in sorted(targets-resolved)]
    for c in report['candidates']:
        table,hits,digest=mappings[c['id']];assert (c['preferred_cmap'],c['requested_hits'],c['sha256'])==(table,len(hits),digest)
    for row in report['witnesses']:
        point=int(row['private_scalar'][2:],16)
        truth={name:mappings[name][1].get(point,0) for name in report['selected']}
        assert truth==row['membership_gids'] and [k for k,v in truth.items() if v]==[row['id']]
    if report['optimization']['status']=='optimal': assert report['selected']==opt
    assert report['optimization']['lower_bound']<=len(opt)<=report['optimization']['upper_bound']
    print('CLI',repr(text),sorted_ids,'nodes',nodes,'selected',report['selected'],'unresolved',report['unresolved'],'oracle',opt)
    return report
def fixture(*names):return {n:root/'fixtures'/(n+'.ttf') for n in names}
f=fixture('C','A','B')
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    trap=actual('abcdef!',f); assert trap['selected']==['B','C']
    assert actual('abcdef!',dict(f,AA=f['B']))['selected']==['AA','C']
    assert actual('abcdef!',f,0)['optimization']['status']=='incomplete'
    assert actual('',fixture('Legacy'))['selected']==[]
    actual(' ABe\u0301🙂X',fixture('Edge','Conflict','Legacy'))
    genuine={'Serif':'/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf','Sans':'/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','Fixture':root/'fixtures/Edge.ttf'}
    case='Résumé € ⌘ 🙂 𝄞 e\u0301\n'
    real=actual(case,genuine)
    (out/'system-audit.json').write_text(json.dumps(real,indent=2)+'\n')
    assert cli('verify',out/'system-audit.json','--text',case,*fontargs(genuine))['verified']
    good=d/'valid.json';good.write_text(json.dumps(trap))
    verify=lambda p,*flags,expect=0:cli('verify',p,*fontargs(f),*flags,expect=expect)
    sig=['--trusted-key',root/'examples/demo-public.pem','--signature',root/'examples/trap.ed25519']
    assert verify(good,*sig,'--text','abcdef!')['signature']=='trusted key verified'
    edited=d/'changed.json';trap['witnesses'][0]['membership_gids']['C']=9;edited.write_text(json.dumps(trap))
    print('Edited unsigned report:',verify(edited,expect=2))
    print('Edited signed report:',verify(edited,*sig,expect=2))
    print('Mismatched corpus:',verify(good,'--text','abcde!',expect=2))
    candidate=d/'mutated.ttf';candidate.write_bytes(f['C'].read_bytes()+b'X')
    print('Changed valid font bytes:',cli('verify',good,*fontargs(dict(f,C=candidate)),expect=2))
    points=d/'repertoire';points.write_text('U+D7FF..U+E000')
    print('Invalid surrogate-spanning repertoire:',cli('solve','--repertoire',points,*fontargs(f),expect=2))
print('Independent program and CLI evidence passed.')
