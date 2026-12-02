"""Static integer beads only. Compare CLI algebra/roundtrip to independent Python sets."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

root=Path(sys.argv[1]).resolve()
def cli(command,file,*args,code=0):
    p=subprocess.run([sys.executable,'beads.py',command,str(file),*map(str,args)],cwd=root,capture_output=True,timeout=8)
    if code is not None:
        assert p.returncode==code,(p.args,p.stderr)
    return p.returncode,json.loads(p.stdout) if p.stdout else p.stderr.decode().strip()

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp); ndx=root/'examples/beads.ndx'; gro=root/'examples/beads.gro'
    original=ndx.read_bytes()
    assert cli('inspect',ndx,'--total',8)[1]['groups'][0]['entries']==4
    args=['--gro',gro,'--group','A','--group','B']
    a=cli('audit',ndx,*args)[1]
    assert cli('audit',ndx,*args,'--require-partition',code=1)[1]['gap_sample']==[3,6,7]
    derived=d/'unassigned.ndx'
    v=cli('derive',ndx,'--gro',gro,'--expr','~(A|B)','--name','Unassigned','--trace',2,'--trace',3,'--out',derived)[1]
    assert derived.read_bytes()==b'[ Unassigned ]\n3 6 7\n' and v['export']['sha256']==hashlib.sha256(derived.read_bytes()).hexdigest()
    assert cli('inspect',derived,'--total',8)[1]['groups'][0]['unique']==3
    assert [r['selected'] for r in v['trace']]==[False,True]
    assert ndx.read_bytes()==original
    print('fixture histogram',a['multiplicity_histogram'],'trace',v['trace'],'export',v['export']['sha256'])
    rng=random.Random(8806);universe=set(range(1,258))
    A,B,C=({i for i in universe if rng.randrange(7)<t} for t in [2,3,4])
    groups=[('west',A),('east band',B),('rim',C)]
    custom=d/'sieve.ndx'
    with custom.open('w',encoding='utf-8') as out:
        for name,s in groups:
            chosen=sorted(s); vals=chosen[::-1]+chosen[:2]
            out.write(f'[ {name} ]\n')
            for i in range(0,len(vals),13): out.write(' '.join(map(str,vals[i:i+13]))+'\n')
    tests=[('~(west | "east band") & rim',(universe-(A|B))&C),('west ^ ("east band"-rim)',A^(B-C)),
           ('#2 & ~west | "east band"',(C-A)|B),('~(rim-rim)',universe)]
    for i,(expr,expected) in enumerate(tests):
        out=d/f'export-{i}.ndx'
        rec=cli('derive',custom,'--total',257,'--expr',expr,'--out',out)[1]
        flat=[int(x) for l in out.read_text().splitlines()[1:] for x in l.split()]
        assert flat==sorted(expected)
        assert cli('inspect',out,'--total',257)[1]['groups'][0]['unique']==len(expected)==rec['members']
    r=cli('audit',custom,'--total',257,'--group','west','--group','"east band"','--group','rim','--limit',4)[1]
    h=Counter(sum(k in s for s in (A,B,C)) for k in universe)
    assert r['multiplicity_histogram']=={str(k):v for k,v in h.items()} and r['overlaps']==h[2]+h[3]
    print('N=257, 4 expression exports', [len(e) for _,e in tests], 'three-group histogram',sorted(h.items()))
    huge=cli('derive',ndx,'--total',2147483647,'--expr','~A')[1]
    assert huge['members']==2147483644 and huge['range_count']==2
    assert cli('derive',ndx,'--total',2147483647,'--expr','~A','--out',d/'huge',code=2)
    assert not (d/'huge').exists()
    print('max topology complement',huge['members'],'ranges',huge['range_sample_inclusive'])
    for label,edit in [('normal',None),('serial_underscore','serial'),('residue_underscore','residue'),('box_underscore','box')]:
        lines=gro.read_text().splitlines()
        if edit=='serial': lines[2]=lines[2][:15]+'  1_2'+lines[2][20:]
        if edit=='residue': lines[2]='  1_2'+lines[2][5:]
        if edit=='box': lines[-1]='1_0.0 1.0 1.0'
        f=d/(label+'.gro');f.write_text('\n'.join(lines)+'\n')
        rc,report=cli('inspect',ndx,'--gro',f,code=None)
        print(label,rc,'accepted' if isinstance(report,dict) else report.replace(str(d),'TEMP'))
