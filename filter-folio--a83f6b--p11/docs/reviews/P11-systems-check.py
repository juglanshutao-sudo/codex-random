import csv, json, math, struct, sys, subprocess, shutil, zlib
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import lsq_linear
from tempfile import TemporaryDirectory
from itertools import product
P=(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/systems-a83'))/'filter-folio--a83f6b--p11'
sys.path.insert(0,str(P))
from solver import solve
def call(*args):
    p=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=P,text=True,capture_output=True)
    print(' '.join(map(str,args)),p.returncode,(p.stdout or p.stderr).strip()[-230:])
    return p.returncode
def dec(a):
    return ((a/255+.055)/1.055)**2.4 if a/255>.04045 else a/(255*12.92)
def enc(x):
    return math.floor((12.92*x if x <=.0031308 else 1.055*x**(1/2.4)-.055)*255+.5)
def chunk(t,d):
    return struct.pack('!I',len(d))+t+d+struct.pack('!I',zlib.crc32(t+d)&0xffffffff)
def lowbits(path):
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!IIBBBBB',4,1,2,0,0,0,0))+chunk(b'IDAT',zlib.compress(bytes([0,0x1b])))+chunk(b'IEND',b''))
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    for sample in ('tide','window'):
        assert call('folio.py','render','examples/'+sample,root/sample)==0
        assert call('verify.py','examples/'+sample,root/sample)==0
    vals=[0,3,75,128,177,255]
    src=np.array(list(product(vals,repeat=2)), dtype='uint8')
    for j,n in enumerate(('a','b')):
        Image.fromarray(src[:,j].reshape(6,6)).save(root/(n+'.png'))
    folder=root/'src'
    assert call('folio.py','new',root/'a.png',root/'b.png',folder)==0
    settings=json.loads((folder/'folio.json').read_text())
    m=np.array([[.81,.05,.14],[.32,.51,.17]])
    lo=np.array([24,37,54]);hi=np.array([128,176,201])
    settings.update(matrix=m.tolist(),rgb_low=lo.tolist(),rgb_high=hi.tolist())
    (folder/'folio.json').write_text(json.dumps(settings))
    moved=root/'moved';folder.rename(moved);(root/'a.png').unlink();(root/'b.png').unlink()
    out=root/'proof';assert call('folio.py','render',moved,out)==0
    csv_data=list(csv.DictReader((out/'pairs.csv').open()))
    codes=np.asarray(Image.open(out/'composite.png')).reshape(-1,3)
    a=np.vectorize(dec)(lo); b=np.vectorize(dec)(hi)
    targets=np.vectorize(dec)(src);max_gap=0;baseline=[];fit=[];file_err=[];basefile=[]
    opt=solve(targets,m,a,b)
    for i,(y,c,r) in enumerate(zip(targets,codes,csv_data)):
        oracle=lsq_linear(m,y,bounds=(a,b),method='bvls',tol=1e-13)
        loss=lambda q:sum((m@q-y)**2)
        x=np.clip([y[0],y[1],y[1]],a,b)
        max_gap=max(max_gap,abs(loss(opt[i])-loss(oracle.x)))
        basefile.append(loss(np.vectorize(dec)(np.vectorize(enc)(x))))
        baseline.append(loss(x));fit.append(loss(opt[i]))
        rs=m@np.vectorize(dec)(c)-y;file_err.append(sum(rs**2))
        assert all(int(r[k])==v for k,v in zip(('R','G','B'),c))
        assert all(abs(float(r[k])-v)<1e-12 for k,v in zip(('red_residual','cyan_residual'),rs))
        for j,n in enumerate(('red','cyan')):
            assert Image.open(out/(n+'-proof.png')).getpixel((i%6,i//6))==enc(rs[j]+y[j])
    assert max_gap<1e-10
    print('oracle 36 bounded pairs max loss difference',max_gap,'sum squared both targets direct/fit',sum(baseline),sum(fit),'export direct/fit',sum(basefile),sum(file_err))
    (out/'pairs.csv').write_text((out/'pairs.csv').read_text().replace('0,0,1,24,37,54','0,0,2,24,37,54',1))
    assert call('verify.py',moved,out)!=0
    lowbits(root/'4levels.png')
    print('IHDR two bit depth', (root/'4levels.png').read_bytes()[24])
    call('folio.py','new',root/'4levels.png',root/'4levels.png',root/'gray2')
    settings['matrix']=[[str(x) for x in row] for row in settings['matrix']]
    (moved/'folio.json').write_text(json.dumps(settings))
    rc=call('folio.py','render',moved,root/'string-matrix')
    if rc==0: call('verify.py',moved,root/'string-matrix')
