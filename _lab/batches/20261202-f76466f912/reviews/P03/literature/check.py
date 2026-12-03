"""Run with the reviewed project as the working directory."""
import json,subprocess,math
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.stats import f,t
for design in ("0,2,4,6","10000000000000000,10000000000000002,10000000000000004,10000000000000006"):
    cmd=["python","-B","run.py","--design="+design,"--seed","311","--reps","16000"]
    result=subprocess.run(cmd,capture_output=True,text=True)
    if result.returncode:
        print("rejected",design,result.returncode,result.stderr.strip());continue
    g=json.loads(result.stdout)
    print(design,[(r["domain"],r["t_hits"],r["WH_hits"]) for r in g["domains"]],"first s",g["first_fit"]["s"])
for radius in (0,.25,1,4,math.inf):
    w=2*math.atan(radius)
    def coverage(c):
        def rad(m):return f.cdf((c/m)**2/2,2,10)
        return (w*rad(1)+2*quad(lambda u:rad(math.cos(u)),0,(math.pi-w)/2)[0])/math.pi
    p=t.isf(.025,10);b=(2*f.isf(.05,2,10))**.5;c=brentq(lambda k:coverage(k)-.95,1,4)
    print(radius,*(round(x,9) for x in [coverage(p),coverage(b),c,c/b]))
