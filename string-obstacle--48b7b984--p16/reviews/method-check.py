"""A symbolic contact-transition oracle on two stiffness profiles; exact energy difference certificate."""
import json
import subprocess
import sys
import tempfile
from fractions import Fraction as F
from pathlib import Path
root=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as t:
    src=Path(t)/'case.json'
    for name,k in [('uniform',[F(1)]*4),('graded',list(map(F,['1','4','1/2','2'])))]:
        # With node 1 bearing, solve the remaining 2x2 equations directly.
        _,a,b,c=k
        determinant=(a+b)*(b+c)-b*b
        first=a*b/(a+2*b)
        second=a
        print(name,'transition loads',first,second)
        for p in sorted({F(0),first-F(1,100),first,first+F(1,100),second-F(1,100),second,second+F(1,100)}):
            if p<=first:
                v=(a*(b+c)-p*(2*b+c))/determinant
                w=(a*b-p*(a+2*b))/determinant
            elif p<=second:
                v=(a-p)/(a+b);w=F(0)
            else:
                v=w=F(0)
            expected=[F(0),F(1),v,w,F(0)]
            src.write_text(json.dumps(dict(ends=[0,0],h=[1,0,0],p=[str(p)]*3,k=list(map(str,k)))))
            obj=json.loads(subprocess.check_output([sys.executable,'-B',str(root/'string_lab.py'),str(src),'--oracle']))
            envelope=obj['envelope'];clip=obj['clip']
            assert list(map(F,envelope['u']))==expected==list(map(F,obj['oracle']['u']))
            # Exact convex quadratic identity, independent of the product's energy difference calculation.
            delta=[F(u)-v for u,v in zip(clip['u'],expected)]
            grad=[k[i]*(expected[i+1]-expected[i])-k[i+1]*(expected[i+2]-expected[i+1])+p for i in range(3)]
            assert grad==list(map(F,envelope['r'])) and min(grad)>=0
            second_order=sum(c*(b-a)**2/2 for a,b,c in zip(delta,delta[1:],k))
            certificate=sum((di*ri for di,ri in zip(delta[1:-1],grad)),F())+second_order
            assert certificate==F(clip['energy'])-F(envelope['energy']) and certificate>=0
            assert clip['kkt']==(p>=second)
            print('p',p,'u2/u3',f'{v},{w}','states',','.join(envelope['state']),'clip_kkt',clip['kkt'],
                  'excess',str(certificate))
