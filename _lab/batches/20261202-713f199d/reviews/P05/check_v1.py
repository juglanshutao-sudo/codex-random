"""Independent CLI checks. Pass the reviewed project directory as argv[1]."""
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

import numpy as np

root = Path(sys.argv[1]).resolve()
runner = root/'witness.py'
print('witness.py SHA-256:',hashlib.sha256(runner.read_bytes()).hexdigest())

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/'manual.svx'

    def run(rows, fmt='json'):
        path.write_text('\n'.join(rows)+'\n', encoding='utf-8')
        return subprocess.run([sys.executable, str(runner), str(path), '--format', fmt],
                              text=True, capture_output=True)

    for token in ['1_2','1e1','１２']:
        res = run(['a b 2 90 0',f'b a {token} 270 0'])
        model = json.loads(res.stdout)['components'][0] if res.returncode == 0 else None
        print('token',ascii(token),'exit',res.returncode,'closure_m',
              model['cycles'][0]['misclosure_m'] if model else None,'stderr',res.stderr.strip())
    res = run(['a k 2 90 0','K a 2 270 0'])
    print('Kelvin symbol alias exit',res.returncode,'loops',
          json.loads(res.stdout)['components'][0]['independent_cycles'] if res.returncode == 0 else None)

    for n in [1, 128]:
        rows = ['a b 1.0 0 0','a b 1.1 0 0']
        for i in range(n-1):
            rows.extend([f'a c{i} 2 90 0']*2)
        g = json.loads(run(rows).stdout)['components'][0]
        md = run(rows,'md').stdout
        print('rings',n,'status',g['status'],'rms',g['rms_m'],'largest closure',
              max(c['misclosure_m'] for c in g['cycles']),'field order', '外业复核顺序' in md)
    # Compare every model against ordinary anchored station-coordinate least squares;
    # omitting an observation and refitting uses no cycle-space code.
    rng = random.Random(14073)
    worst = 0
    count = 0
    for trial in range(40):
        nodecount = rng.randint(4,9)
        pairs = [(j,j+1) for j in range(nodecount-1)]
        pairs += [tuple(rng.sample(range(nodecount),2)) for _ in range(rng.randint(3,9))]
        A=np.zeros((len(pairs),nodecount))
        observed=[]
        rows=[]
        for i,(a,b) in enumerate(pairs):
            A[i,a],A[i,b] = -1,1
            length,az,inc=rng.uniform(.5,15),rng.uniform(0,360),rng.uniform(-80,80)
            rows.append(f'n{a} n{b} {length:.12f} {az:.12f} {inc:.12f}')
            az,inc=np.deg2rad([az,inc])
            observed.append(length*np.array([np.cos(inc)*np.sin(az),np.cos(inc)*np.cos(az),np.sin(inc)]))
        Y=np.array(observed)
        def loss(mat,vec):
            coord, *_=np.linalg.lstsq(mat[:,1:],vec,rcond=None)
            return float(np.sum((mat[:,1:]@coord-vec)**2))
        model=json.loads(run(rows).stdout)['components'][0]
        worst=max(worst,abs(loss(A,Y)-model['sse_m2']))
        for c in model['candidates']:
            row=c['line']-1
            keep=np.arange(len(A))!=row
            worst=max(worst,abs(loss(A[keep],Y[keep])-c['after_sse_m2']))
            count+=1
    print('least squares countercheck: graphs',40,'nonbridge deletions',count,'max SSE error',worst)
    assert worst < 1e-8
