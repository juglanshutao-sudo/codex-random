"""Independent confidence-region and residual checks. Run from frozen project root."""
import csv
import json
from math import asin,degrees,erfc,sqrt
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np

with tempfile.TemporaryDirectory() as work:
    path=Path(work)/"fit.csv"
    def fit(angles, values, sigma):
        with path.open("w") as f:
            w=csv.writer(f)
            w.writerow(["angle_deg","intensity"])
            w.writerows(zip(angles,values))
        return json.loads(subprocess.check_output([sys.executable,"-B","analyzer.py","fit",str(path),
                                                  "--sigma",str(sigma)]))
    for axis in (0,37,179):
        angles=np.array([0,45,90,135])+23
        phase=2*np.deg2rad(angles)
        A=np.array([np.ones(4),np.cos(phase),np.sin(phase)]).T/2
        theta=2*np.deg2rad(axis)
        stokes=[100,20*np.cos(theta),20*np.sin(theta)]
        # Exact orthogonal component of the uniform four-angle design.
        values=A@stokes+np.array([1,-1,1,-1])*1.5
        r=fit(angles,values,1)
        model=r["model_fit"]
        assert np.isclose(model["chi_square"],9) and np.isclose(model["p_value"],erfc(3/sqrt(2)))
        e=r["polarization_ellipse"]
        width=degrees(asin(sqrt(5.99146454710798*2)/20))
        assert np.isclose(e["mahalanobis_sq"],200) and np.isclose(e["axis_interval"]["width_deg"],width)
        print("axis",axis,"model",model["status"],"chi2",round(model["chi_square"],6),
              "width_deg",round(width,6),"wrap",e["axis_interval"]["wraps_zero"])
    # Rotate both a narrow instrument and a short-principal-axis nonzero signal.
    for rot in (0,51):
        angles=np.array([0.,5.,10.,15.])+rot
        phase=2*np.deg2rad(angles)
        A=np.array([np.ones(4),np.cos(phase),np.sin(phase)]).T/2
        C=np.linalg.inv(A.T@A)[1:,1:]
        values, axes=np.linalg.eigh(C)
        qu=4*sqrt(values[0])*axes[:,0]
        r=fit(angles,A@[100,*qu],1)
        e=r["polarization_ellipse"]
        t=np.linspace(0,2*np.pi,40001)
        vectors=qu[:,None]+axes@np.diag(np.sqrt(5.99146454710798*values))@np.array([np.cos(t),np.sin(t)])
        errors=np.rad2deg(np.unwrap(np.arctan2(vectors[1],vectors[0])))/2
        w=np.ptp(errors)
        assert np.isclose(w,e["axis_interval"]["width_deg"],atol=1e-6)
        assert np.isclose(e["mahalanobis_sq"],16) and r["axis_status"]=="low_signal"
        print("narrow rotation",rot,e["zero_test"],"D2",round(e["mahalanobis_sq"],6),"sampled width",w)
    r=fit([0]*4,[8,7,9,8],0)
    assert r["polarization_ellipse"] is None and r["model_fit"]["status"]=="exact_inconsistent"
    print("rank-one, zero noise with conflicting readings",r["model_fit"]["status"])
