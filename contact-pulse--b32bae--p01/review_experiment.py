"""Reproduce independent-review challenges for boundary probes, import and repeated readings."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
from scipy.stats import norm, binomtest
from experiment import write_csv, write_json
from inverse import CUT
from thermal import Slab
from v0 import plateau

ROOT = Path(__file__).resolve().parent


def import_fit(config, records, folder):
    folder.mkdir(parents=True,exist_ok=True)
    write_json(folder/"config.json",config)
    write_csv(folder/"readings.csv",records)
    command = [sys.executable,str(ROOT/"experiment.py"),"--config",str(folder/"config.json"),
               "--fit",str(folder/"readings.csv"),"--stage","plateau","--side","cross",
               "--out",str(folder/"out")]
    result = subprocess.run(command,capture_output=True,text=True,check=True)
    return json.loads(result.stdout)


def run(c,out):
    out.mkdir(parents=True,exist_ok=True)
    q,r,b = c["flux_W_m2"],c["R_m2K_W"],c["B_m2K_W"]
    x = c["cross_probes_m"]
    boundary = []
    for n in (2,12,24):
        end = sum(c["thickness_m"])
        probes = [0,end,c["thickness_m"][0]/(2*n),end-c["thickness_m"][1]/(2*n)]
        model = Slab(c,n,probes,[2.,150.,1200.])
        for B in (0.,b):
            for t,temps in zip(model.t,model.response(r,B,q)):
                hot,cool,first,last = temps
                end_flux = last/(B+model.half[-1])
                boundary.append(dict(n=n,time_s=t,B_m2K_W=B,hot_K=hot,cool_K=cool,
                    first_centre_K=first,last_centre_K=last,end_flux_W_m2=end_flux,
                    hot_error_K=hot-first-q*model.half[0],cool_error_K=cool-B*end_flux))
    write_csv(out/"boundary_faces.csv",boundary)
    mean = plateau(c,x,r,b,q)
    # An actual CLI re-fit for each version of the reviewer-provided CSV.
    with TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        observations = plateau(c,x,.0005,.003,q)
        external = [dict(probe1_K=observations[0],probe2_K=observations[1])]*16
        lo = {k:v for k,v in c.items() if k not in ("times_s","same_probes_m","weak_flux_W_m2",
             "R_m2K_W","B_m2K_W","truth_cells_per_layer","repeats","seed")}
        lo["R_search_max"] = .002
        imports = []
        for label,config in [("truth_above_window",dict(c,R_search_max=.002)),
                             ("truth_inside_window",dict(c,R_search_max=.002,R_m2K_W=.0001)),
                             ("only_fit_settings",lo)]:
            fit = import_fit(config,external,scratch/label)
            imports.append(dict(config_case=label,R_fit_m2K_W=fit["R_fit_m2K_W"],
                B_fit_m2K_W=fit["B_fit_m2K_W"],low_m2K_W=fit["low_m2K_W"],high_m2K_W=fit["high_m2K_W"]))
        write_csv(out/"external_window.csv",imports)
        sensitivity = []
        for n in (2,16):
            for group in (False,True):
                record = dict(probe1_K=mean[0]+.08,probe2_K=mean[1]-.08)
                if group:
                    record["unit_id"]="capture-01"
                records = [record]*n
                fit = import_fit(c,records,scratch/f"{n}-{group}")
                if n==16 and group:
                    write_csv(out/"one_capture.csv",records)
                sensitivity.append(dict(rows=n,model=fit["measurement"]["noise_model"],
                    independent_units=fit["measurement"]["independent_units"],R_fit_m2K_W=fit["R_fit_m2K_W"],
                    low_m2K_W=fit["low_m2K_W"],high_m2K_W=fit["high_m2K_W"],width_m2K_W=fit["width_m2K_W"]))
        write_csv(out/"copy_intervals.csv",sensitivity)
    # Closed-form cross-plateau difference; the projected intervals are interior here.
    sigma = c["sigma_K"]
    err = np.random.default_rng(7142).normal(0,sigma,(1000,2))
    estimate = r+(err[:,0]-err[:,1])/q
    raw, summary = [],[]
    for label,effective_n in [("independent_rows",16),("independent_unit_means",1)]:
        half = np.sqrt(CUT)*sigma*np.sqrt(2/effective_n)/q
        inside = np.abs(estimate-r)<=half
        for i,fit in enumerate(estimate):
            raw.append(dict(trial=i,model=label,probe1_K=mean[0]+err[i,0],probe2_K=mean[1]+err[i,1],
                            R_fit_m2K_W=fit,low_m2K_W=fit-half,high_m2K_W=fit+half,covered=int(inside[i])))
        hits = int(inside.sum())
        ci = binomtest(hits,len(err)).proportion_ci(method="wilson")
        summary.append(dict(model=label,trials=len(err),coverage_count=hits,coverage=hits/len(err),
                            wilson_low=ci.low,wilson_high=ci.high,
                            analytical_coverage=2*norm.cdf(np.sqrt(CUT/effective_n))-1))
    write_csv(out/"copy_coverage_trials.csv",raw)
    write_csv(out/"copy_coverage.csv",summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args = p.parse_args()
    run(json.loads((ROOT/"example.json").read_text()),args.out)
