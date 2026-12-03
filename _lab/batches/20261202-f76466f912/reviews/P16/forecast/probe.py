from pathlib import Path
from fractions import Fraction
import json,subprocess,sys
folder=Path(sys.argv[1]).resolve()
def audit(word):
    return json.loads(subprocess.check_output([sys.executable,'-B',str(folder/'weigh.py'),'audit','--summary','--history','01','--bits',word]))
for word in ['001','100']:
    r=audit(word)
    prior=Fraction(r['audit']['marginal'])
    # Compute the forecast using explicit enumerated model likelihood for each extension.
    ps=[Fraction(audit(word+b)['audit']['marginal'])/prior for b in '01']
    assert sum(ps)==1 and ps==[Fraction(r['next_p0']),Fraction(r['next_p1'])]
    print(word,prior,'explicit extension ratios',*ps,'audit keys',sorted(r['audit']))
