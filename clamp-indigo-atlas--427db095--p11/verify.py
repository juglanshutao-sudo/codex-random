"""Exercise fold endpoints, monotonicity, registration, CLI failures and byte replay."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image
from studio import edition,trace
from textile import Setup, unfold, layer


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--replay',action='store_true',help='compare a full default rebuild with included edition')
    args=p.parse_args()
    result=[]
    for cols,rows in [(1,1),(4,2),(5,3),(4,3),(5,2)]:
        cfg=Setup(cols,rows,48,49)
        assert sorted(layer(cfg,r,c) for r in range(rows) for c in range(cols))==list(range(cols*rows))
        for b in ('drift','sill','open','sealed'):
            zero,a,d,f=[unfold(cfg,b,t) for t in (0,0.9,1.65,2.7)]
            assert zero.max()==0 and a.min()>=0 and np.all(d>=a) and np.all(f>=d)
            seam=[0.]
            for j in range(1,cols):
                seam.append(np.abs(f[:,j*cfg.px]-f[:,j*cfg.px-1]).max())
            for i in range(1,rows):
                seam.append(np.abs(f[i*cfg.px]-f[i*cfg.px-1]).max())
            assert max(seam)<1e-12
            op=unfold(cfg,'open',2.7)
            assert np.all(op>=f)
            if b=='sealed': assert f.max()==0
            for x,y in [(0,0),(13,24),(cfg.cols*cfg.px-2,cfg.rows*cfg.px-1)]:
                assert trace(cfg,b,2.7,x,y)['uptake']==f[y,x]
            result.append(dict(shape=[cols,rows],board=b,zero_max=float(zero.max()),seam=float(max(seam)),
                               avg=[round(float(v.mean()),6) for v in (a,d,f)]))
    tests=[['--pitch','nan'],['--rows','0'],['--doses','0.9','0.8','1.1'],['--trace','-1','10'],['--trace','2','3','--dose','nan']]
    for opts in tests:
        cmd=subprocess.run([sys.executable,'-B','studio.py']+opts,capture_output=True,text=True)
        assert cmd.returncode==2,(opts,cmd.stderr)
    print(json.dumps(result,indent=2))
    print('CLI rejected:',tests)
    if args.replay:
        with tempfile.TemporaryDirectory(prefix='p11-replay-') as td:
            dest=Path(td)
            edition(Setup(),[0.9,1.65,2.7],dest)
            built={p.name:digest(p) for p in dest.iterdir()}
            saved={p.name:digest(p) for p in Path('edition').iterdir()}
            assert built==saved
            print('Full default edition, identical bytes:',json.dumps(built,indent=2))
            for p in dest.glob('*.png'):
                with Image.open(p) as img:
                    img.load()
                    assert img.size==(960,576)
            print('All nine PNGs decoded at 960 x 576.')


if __name__=='__main__':main()
