import subprocess,tempfile,json,math
from decimal import Decimal as D, getcontext
getcontext().prec=70
from pathlib import Path
from inference import interval
q=10**-.5
covered=[k for k in range(60) if interval(1,k,.5)[0]<=1<=interval(1,k,.5)[1]]
print('one-event exact coverage',sum((1-q)*q**k for k in covered),'included counts',covered,'omitted tail <=',q**60)
for count in [100,10**12,10**16,10**20]:
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'large.csv';p.write_text(f'mag,count\n2.0,{count}\n2.5,{count}\n')
        r=json.loads(subprocess.check_output(['python3','-B','magnitude_steps.py',str(p),'--width','.5','--first-center','2','--json']))['results'][0]
        lo,hi=r['lr95']
        # Expected full width in b units from Fisher information for geometric mean 0.5
        n=2*count
        w=2*1.95996398454/(math.sqrt(n*.5*1.5)*.5*math.log(10))
        target=D("3.841458820694124")
        end=D(3).ln()
        def ll(x):
            return D(n)*(1-(-x).exp()).ln()-D(count)*x
        top=ll(end)
        def root(left, right, side):
            for _ in range(130):
                mid=(left+right)/2
                if (2*(top-ll(mid))>target)==side: left=mid
                else: right=mid
            return (left+right)/2
        ref=float((root(end,2*end,False)-root(D(0),end,True))/(D('.5')*D(10).ln()))
        print('n',n,'actual width',hi-lo,'70-digit LR width',ref,'asymptotic',w,'ratio',(hi-lo)/ref)
