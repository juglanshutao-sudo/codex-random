"""Run with python check-v4.py <project>. Accept only complete or wholly absent global fields."""
import copy,itertools,json,sys
from pathlib import Path
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from verify_cut import verify
design=json.loads((root/'examples/bridge.json').read_text())
report=json.loads((root/'evidence/cut-baseline.json').read_text())
keys=['all_pair_certificates','design_breakdown_number','most_vulnerable_pairs']
for k in range(4):
    for kept in itertools.combinations(keys,k):
        test=copy.deepcopy(report)
        for key in set(keys)-set(kept):del test[key]
        try:result=verify(design,test)
        except ValueError:result='rejected'
        assert result==('rejected' if 0<k<3 else 1 if k==0 else 15)
        print('present',kept,'result',result)
for invalid in (True,1.0,'1'):
    test=copy.deepcopy(report);test['design_breakdown_number']=invalid
    try:verify(design,test)
    except ValueError:print(repr(invalid),'rejected')
    else:raise AssertionError('false breakdown value accepted')
