import json, random, sys
from pathlib import Path
import subprocess

snap=Path(sys.argv[1])
sys.path.insert(0,str(snap))
import pyramid
rng=random.Random(160015)

def line(xs):
    n=len(xs)
    if n==1: return xs[:]
    def u(i):
        t=i%(2*n-2)
        return xs[min(t,2*n-2-t)]
    def d(i):
        return u(i)-(u(i-1)+u(i+1))//2
    return [u(i)+(d(i-1)+d(i+1)+2)//4 for i in range(0,n,2)]+[d(i) for i in range(1,n,2)]

def transpose(a):return list(map(list,zip(*a)))

def expected(a):
    if len(a)==len(a[0])==1: return a
    b=transpose([line(col) for col in transpose([line(row) for row in a])])
    h,w=(len(b)+1)//2,(len(b[0])+1)//2
    s=expected([row[:w] for row in b[:h]])
    return [s[i]+row[w:] if i<h else row for i,row in enumerate(b)]

for h in [1,2,3,4,7,12,17]:
    for w in [1,2,3,4,7,12,17]:
        a=[[rng.randrange(-2**100,2**100) for x in range(w)] for y in range(h)]
        p=pyramid.analyze(a)
        assert p['packed']==expected(a)
        assert pyramid.synthesize(p)==a
print('full recursive coefficient layout + round trip: 49 signed 101-bit rectangular inputs passed')

def call(*args):
    return subprocess.run([sys.executable,'-B',str(snap/'lift.py'),*args],
        text=True,capture_output=True)
c=Path('camera')
original=(c/'camera.pgm').read_bytes().split(b'\n',3)[-1]
restored=json.loads((c/'edited-image.json').read_text())
d=[v-a for v,a in zip(sum(restored,[]),original,strict=True)]
print('independent edit diff',sum(x!=0 for x in d),max(map(abs,d)),sum(x*x for x in d))
print('standard confirmation')
for name,raw in [('comment8',b'P5\n1 1\n255# header\n#'),
                 ('comment16',b'P5\n1 1\n4095# header\n\x01\x23'),
                 ('hashpixel',b'P5\n1 1\n255\n#'),
                 ('spacepixel',b'P5\n1 1\n255\n ')]:
    Path(name+'.pgm').write_bytes(raw)
    p=call('encode',name+'.pgm',name+'.json')
    print(name,p.returncode,p.stderr.strip() or json.loads(Path(name+'.json').read_text())['packed'])
