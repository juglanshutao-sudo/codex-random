"""Independent fit, angular geometry and zero-rate probes for fixed four-exposure designs."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np

p=Path.cwd()
with TemporaryDirectory() as tmp:
    work=Path(tmp)
    def fit(label,angles,values,sigma):
        f=work/(label+".csv")
        with f.open("w") as out:
            w=csv.writer(out)
            w.writerow(["angle_deg","intensity"])
            w.writerows(zip(angles,values))
        return json.loads(subprocess.check_output([sys.executable,"-B","analyzer.py","fit",f,"--sigma",str(sigma)]))
    ang=[0,45,90,135]
    vals=[40,25,10,25]
    d=fit("expected",ang,vals,1)
    interval=d["polarization_ellipse"]["axis_interval"]
    # For Q=30,U=0 the covariance is 2I. AoLP is half the Stokes-plane angle.
    half=math.degrees(math.asin(math.sqrt(-2*math.log(.05)*2)/30))/2
    assert abs(interval["width_deg"]-2*half)<1e-11 and interval["wraps_zero"]
    print("isotropic circle, analytical halfwidth",half,"returned",interval)
    for sigma in [1,0]:
        r=fit("orthogonal"+str(sigma),ang,[x+y for x,y in zip(vals,[8,-8,8,-8])],sigma)
        print("orthogonal perturbation",sigma,"rank",r["rank"],r["model_fit"],r["polarization_ellipse"]["zero_test"])
        if sigma: assert r["model_fit"]["chi_square"]==256
        else: assert r["polarization_ellipse"]["axis_interval"] is None
    r=fit("rank1",[14]*4,[1,3,1,3],1)
    chk=r["model_fit"]
    t=2
    p3=math.erfc(math.sqrt(t))+2*math.sqrt(t/math.pi)*math.exp(-t)
    print("rank1,df3",chk)
    assert r["stokes"] is None and abs(chk["p_value"]-p3)<1e-13
    destination=work/"null"
    subprocess.check_output([sys.executable,"-B","analyzer.py","study",destination,
        "--degree","0","--axes","14","--sigma","2","--seed","905","--trials","15000"])
    result=json.loads((destination/"report.json").read_text())
    noise=np.genfromtxt(destination/"noise.csv",delimiter=",",skip_header=1)[:,2:]
    for name,plan in result["designs"].items():
        theta=np.radians(2*np.array(plan["angles_deg"]))
        x=np.column_stack([np.ones(4),np.cos(theta),np.sin(theta)])/2
        A=np.linalg.inv(x.T@x)@x.T
        fitted=(noise@A.T)[:,1:]
        cov=(4*A@A.T)[1:,1:]
        D2=np.einsum("ni,ij,nj->n",fitted,np.linalg.inv(cov),fitted)
        ellipse=int(np.sum(D2>-2*math.log(.05)))
        disk=int(np.sum(np.sum(fitted**2,axis=1)>-2*math.log(.05)*max(np.linalg.eigvalsh(cov))))
        observed=result["cases"][0]["plans"][name]["statistics"]
        assert (ellipse,disk)==(observed["ellipse_nonzero_count"],observed["axis_resolved_count"])
        print("15k zero polarization",name,"ellipse",ellipse,"disk",disk,"angle MAE",observed["axis_mae_resolved_deg"])
