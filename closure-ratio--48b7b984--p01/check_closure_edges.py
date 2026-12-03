"""Exercise exact-closure correlations through the CLI; print cases for replay."""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

root=Path(__file__).resolve().parent
cases=[
    ('reported', '1e-200', '2e-200', '1e-200', '1e-200', '0', 'defined', -1.0),
    ('default_relative_tolerance', '1e-200', '2e-200', '1e-200', '1e-200', '1e-12','near_constant:a', None),
    ('representable_neighbor', '1e-200', '2e-200', '1e-200', '1e-200','9e-201','defined',-1.0),
    ('above_relative_range', '1e-200', '2e-200', '1e-200', '1e-200','1e-200','near_constant:a',None),
    ('truly_constant_a', '1e-200', '2e-200', '2e-200', '1e-200','0','constant:a',None),
    ('full_range_exponents','1e-5000', '2e-5000', '1e-5000', '1e-5000','0','defined',-1.0),
]
with tempfile.TemporaryDirectory() as temp:
    path=Path(temp)/'sample.csv'
    for name,b1,b2,c1,c2,tol,status,wanted in cases:
        path.write_text(f'sample,a,b,c\nu,1,{b1},{c1}\nv,1,{b2},{c2}\n')
        args=[sys.executable,str(root/'closure.py'),str(path),'--pair','a','b','--tol',tol,'--scales','3.1','.7']
        result=json.loads(subprocess.check_output(args))
        v=result['views'][0]
        record=dict(case=name,tol=tol,pearson=v['pearson'],scaled_pearson=v['scaled_pearson'],vlr=v['vlr'])
        print(json.dumps(record),flush=True)
        assert v['pearson']==v['scaled_pearson']==dict(value=wanted,status=status), name
        assert math.isclose(v['vlr'],math.log(2)**2/2,rel_tol=1e-14)
    path.write_text('sample,a,b,c\nu,1e5000,1e-5000,1e-5000\nv,1e5000,2e-5000,1e-5000\nw,1e5000,3e-5000,4e-5000\n')
    args=[sys.executable,str(root/'closure.py'),str(path),'--pair','a','b','--tol','0']
    view=json.loads(subprocess.check_output(args))['views'][0]
    # To float accuracy, centered a follows -(b+c) and b follows (1,2,3).
    expected=-5/math.sqrt(28)
    assert abs(view['pearson']['value']-expected)<1e-14
    print(json.dumps(dict(case='three_rows_ten_thousand_decades',reference=expected,pearson=view['pearson'])))
    path.write_text('sample,a,b,c\nu,1,.5,.5\nv,3,3,2\n')
    for tol, status, wanted in [('0.25','near_constant:a',None),('0.24999999999999999999','defined',-1.0)]:
        args=[sys.executable,str(root/'closure.py'),str(path),'--pair','a','b','--tol',tol]
        v=json.loads(subprocess.check_output(args))['views'][0]
        assert v['pearson']==dict(value=wanted,status=status)
        print(json.dumps(dict(case='exact_tolerance_boundary',tol=tol,pearson=v['pearson'])))
