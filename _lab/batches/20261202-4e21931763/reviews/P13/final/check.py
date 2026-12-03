"""Review an extracted P13 V3 subtree with Python stdlib."""
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
def cli(*args, code=0):
    run = subprocess.run([sys.executable, '-B', str(root/'duet.py'), *map(str,args)],
                         capture_output=True,text=True)
    assert run.returncode == code, (args,run.returncode,run.stdout,run.stderr)
    return run.stdout

def match(vertices):
    if not vertices:
        yield []
        return
    head,*tail = vertices
    for i, mate in enumerate(tail):
        for remaining in match(tail[:i]+tail[i+1:]):
            yield [(head,mate),*remaining]

def contract(pairs, wiring):
    # The reference traverses a two-colour alternating graph. The untouched
    # primary edge does not pass through a removed unary splice.
    links = {}
    for a,b in wiring: links[a]=b; links[b]=a
    splices = {}
    for a,b in pairs: splices[a+'.1']=b+'.1'; splices[b+'.1']=a+'.1'
    seen=set()
    wires=[]
    for begin in sorted(links.keys()-splices.keys()):
        if begin in seen: continue
        seen.add(begin)
        cur=links[begin]
        while cur in splices:
            seen.update((cur,splices[cur]))
            cur=links[splices[cur]]
        seen.add(cur)
        wires.append(sorted([begin,cur]))
    loops=3
    while set(links)-seen:
        cur=next(iter(set(links)-seen))
        while cur not in seen:
            mate=splices[cur]
            seen.update((cur,mate))
            cur=links[mate]
        loops+=1
    return loops,wires

def load(p):return json.loads(p.read_text())
def write(p,v):p.write_text(json.dumps(v))

with tempfile.TemporaryDirectory() as name:
    temp=Path(name)
    ex=root/'examples'
    book=temp/'rule.json';book.write_bytes((ex/'arithmetic.rules.json').read_bytes())
    graph=ex/'join.net.json'
    tr=temp/'trace';end=temp/'end'
    normal=cli('run',book,graph,'--schedule','random','--seed',32871,
               '--save-net',end,'--trace',tr)
    assert '@sum = 3' in normal
    assert json.loads(cli('inspect',book,end))['outputs']['sum']==3
    cli('replay',tr)
    before=(book.read_bytes(),tr.read_bytes(),end.read_bytes())
    same=temp/'trace-hard';os.link(tr,same)
    alias=temp/'input-symbolic';alias.symlink_to(book)
    for a,b in [(tr,tr),(same,tr),(alias,end),(tr,temp/'missing/out')]:
        cli('run',book,graph,'--trace',a,'--save-net',b,code=2)
        assert before==(book.read_bytes(),tr.read_bytes(),end.read_bytes())
    print('Seed 32871: normal sum=3, saved net and trace reopened; four invalid dual-output attempts retained original bytes.')
    cert=temp/'sq'; cli('diamond',book,graph,'--certificate',cert)
    orig=load(cert); cli('check-diamond',cert)
    assert any(k!=v for k,v in orig['bijection'].items())
    for bad in ('edge','survivor','order'):
        c=load(cert)
        if bad=='edge': c['branches'][0]['states'][1]['wires'].pop()
        if bad=='survivor':
            left,right=list(c['bijection'])[:2]
            c['bijection'][left],c['bijection'][right]=c['bijection'][right],c['bijection'][left]
        if bad=='order': c['branches'][0]['order'].reverse()
        broken=temp/'wrong';write(broken,c);cli('check-diamond',broken,code=2)
    saved=cert.read_bytes()
    cli('diamond',book,graph,'--pair','a','left','--pair','a','left','--certificate',cert,code=3)
    assert cert.read_bytes()==saved
    print('10-node renaming square reopens; lost wire, invalid map, inverted order rejected; inapplicable request preserved certificate.')
    ids='abcdef'; ap=list(zip(ids[::2],ids[1::2]))
    primaries=[(a+'.0',b+'.0') for a,b in ap]
    ends=[n+'.1' for n in ids]+['@in','@out']
    count=0
    for pairing in match(ends):
        graph=temp/'wires'
        write(graph,{'nodes':{x:'Tie' for x in ids},'free':['in','out'],'loops':3,'wires':primaries+pairing})
        for keep in range(3):
            reduced=[p for i,p in enumerate(ap) if i!=keep]
            flat=list(itertools.chain.from_iterable([('--pair',a,b) for a,b in reduced]))
            cli('diamond',ex/'splice.rules.json',graph,*flat,'--certificate',cert)
            result=load(cert)
            assert result['status']=='certified'
            loops,wires=contract(reduced,pairing)
            wires=sorted(wires+[sorted(primaries[keep])])
            for branch in result['branches']:
                last=branch['states'][-1]
                assert last['nodes']=={n:'Tie' for n in ap[keep]}
                assert last['free']==['in','out'] and last['loops']==loops
                assert sorted([sorted(w) for w in last['wires']])==wires
            count+=1
    print(f'105 complete auxiliary matchings × 3 surviving pairs = {count} certificates; both endpoints of each square agree with independent path/cycle oracle.')
