"""Run python check.py <project>."""
from pathlib import Path
import sys
import numpy as np
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from bands import Design,generate,summarize
for offset in [0.,1.e16]:
    x=np.tile([0.,0.,2.],4)+offset
    d=Design.build(x);raw,y=generate(d,'gaussian',128,16000)
    line=summarize(d,raw,.95,'gaussian',0,[('one',(-1,1))])['domains'][-1]
    print('origin',offset,'representable offsets',np.unique(x-x[0]),'mean(z)',d.z.mean(),'line t/WH',line['t_rate'],line['WH_rate'])
for filename in sorted((root/'evidence/v1').glob('*.npz')):
    with np.load(filename) as blob:
        x=blob['x']; y=blob['first_y']; raw=blob['stats']; n=len(x)
        X=np.column_stack((np.ones(n),x)); err=y-(1.5-.75*x)
        fitted=X@np.linalg.lstsq(X,err,rcond=None)[0]
        s=np.linalg.norm(err-fitted)/np.sqrt(n-2);scale=np.sqrt((fitted@fitted)/(s*s))
        assert abs(scale-np.hypot(*raw[0,:2]))<1.e-12
print('recovered each of the 18 raw first fits')
