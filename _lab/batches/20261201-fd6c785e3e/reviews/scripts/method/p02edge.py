"""CLI must accept a valid almost-zero transition and reject an actually negative one."""
import json,subprocess,sys,csv,io
from fractions import Fraction as F
for rho,supported in [("-.03092783505154639",True),("-.0309278350515464",False)]:
    for f in [F,lambda v:F(float(v))]:
        q=(1-f(rho))*f(".03")+f(rho)
        assert (q>=0)==supported
        print("rho",rho,"exact transition",q,float(q))
    run=subprocess.run([sys.executable,"-B","dependence.py","--p",".03","--rho",rho,"--horizon","15","--first","1"],capture_output=True,text=True)
    print("exit",run.returncode,run.stdout or run.stderr,flush=True)
    if supported and run.returncode==0:
        print("accepted risk",next(csv.DictReader(io.StringIO(run.stdout))))
    assert (run.returncode==0)==supported
# Both decimal tokens have the same binary64 value, but exact CLI tokens are
# on opposite sides of -3/97.
pair=("-0.030927835051546391752577319587628865","-0.030927835051546391752577319587628866")
assert float(pair[0])==float(pair[1])
for r,valid in zip(pair,(True,False)):
    q=(1-F(r))*F(".03")+F(r)
    run=subprocess.run([sys.executable,"-B","dependence.py","--p",".03","--rho",r,"--horizon","15","--first","1"],capture_output=True,text=True)
    print("sub-ulp exact transition",q,float(q),"exit",run.returncode)
    assert (q>=0)==valid and (run.returncode==0)==valid
