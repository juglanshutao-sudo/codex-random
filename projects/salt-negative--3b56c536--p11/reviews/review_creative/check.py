import gzip,json,hashlib,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
def run(*args):
    p=subprocess.run([sys.executable,'salt.py',*map(str,args)],capture_output=True,text=True)
    print('salt.py',*args,'exit',p.returncode,'\n',p.stdout,p.stderr,flush=True)
    return p.returncode
def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))
def texts(path):
    return [t.text for t in ET.parse(path).iter() if t.tag.endswith('text')]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
fixture=Path('edition-0073')
with TemporaryDirectory() as temp:
    tmp=Path(temp)
    assert run('grow','--out',tmp/'base')==0
    generated=tmp/'base'
    names=sorted(p.name for p in generated.iterdir())
    assert all(sha(generated/name)==sha(fixture/name) for name in names)
    assert run('grow','--masks','fault','shoals','shoals','--out',tmp/'change','--vector-only')==0
    changed=tmp/'change'
    assert sha(changed/'01-fault.json.gz')==sha(fixture/'01-fault.json.gz')
    assert sha(changed/'02-shoals.json.gz')==sha(changed/'03-shoals.json.gz')==sha(fixture/'03-shoals.json.gz')
    print('identical shipped ensemble',len(names),'one-mask controlled swap preserved two archives and duplicated shoals')
    for j,f in enumerate(sorted(fixture.glob('*.gz'))):
        r=read(f)
        roots={tuple(x):tuple(x) for x in r['seeds']}
        for x,y,px,py in r['events']:
            assert (x,y) not in roots and (px,py) in roots and abs(x-px)+abs(y-py)==1 and 0<=x<150 and 0<=y<180
            roots[x,y]=roots[px,py]
        print(f.name,'deposits',len(r['events']),'occupied',len(roots),'min edge distance',min(min(x,y,149-x,179-y) for x,y in roots))
        out=tmp/('play'+str(j)); assert run('replay',f,'--out',out,'--vector-only')==0
        labels=texts(out/'replay.svg')
        print('replay title and stages',[t for t in labels if 'Attachment' in t or '%' in t])
    assert run('grow','--particles','100','--budget','5','--vector-only','--out',tmp/'partial')==2
    partial=tmp/'partial'
    record=read(partial/'01-fault.json.gz')
    print('partial attachment count and target',len(record['events']),record['target'],'triptych partial',any('PARTIAL' in t for t in texts(partial/'triptych.svg')))
    assert run('replay',partial/'01-fault.json.gz','--vector-only','--out',tmp/'partial_replay')==0
    print('standalone partial replay texts',texts(tmp/'partial_replay/replay.svg'))
    record['events'][0][2:]=[0,0]
    (tmp/'broken.gz').write_bytes(gzip.compress(json.dumps(record).encode()))
    assert run('replay',tmp/'broken.gz','--vector-only','--out',tmp/'broken')==1
    assert not (tmp/'broken').exists()
    altered=read(fixture/'01-fault.json.gz')
    altered['mask']='shoals'
    (tmp/'label.gz').write_bytes(gzip.compress(json.dumps(altered).encode()))
    print('renamed mask in archive only; geometry is still fault')
    run('replay',tmp/'label.gz','--vector-only','--out',tmp/'label')
    if (tmp/'label/replay.svg').exists():print('rendered title',texts(tmp/'label/replay.svg')[0])
