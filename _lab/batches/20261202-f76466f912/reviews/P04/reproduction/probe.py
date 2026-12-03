"""A factorial population oracle for positive-risk times and observation-equivalent tails."""
import fractions,itertools,json,pathlib,subprocess,sys,tempfile
from fractions import Fraction
exe=pathlib.Path(sys.argv[1]).resolve()/'mirror.py'
def analyze(pairs):
    with tempfile.TemporaryDirectory() as tmp:
        f=pathlib.Path(tmp,'cohort.csv')
        f.write_text('time,status\n'+''.join(f"{min(t,c)},{'E' if t<=c else 'C'}\n" for t,c in pairs))
        return json.loads(subprocess.check_output([sys.executable,'-B',str(exe),'analyze',str(f),'--json']))
cases=0
for tm in ((1,1,3),(1,2,3),(2,2,3),(0,1,3)):
    for cm in ((1,2,2),(1,2,3),(0,1,2),(1,1,1)):
        result=analyze(list(itertools.product(tm,cm)))
        for row in result['rows']:
            if row['censor_risk']:
                target=Fraction(sum(c>row['time'] for c in cm),len(cm))
                assert Fraction(row['corrected'])==target
                cases+=1
print('independent exact finite populations = 16; identifiable time checks =',cases)
a=[(1,1),(1,1),(3,2)]
b=[(1,9),(1,9),(3,2)]
assert analyze(a)==analyze(b)
print('same observed table; latent censor medians = 1 and 9; observed corrected median =',analyze(a)['corrected_median'])
