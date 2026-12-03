"""Independent numerical checks from saved raw channels and exported score tables."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def verify(folder):
    spec=json.loads(Path(__file__).with_name("robust-protocol.json").read_text())
    chosen=json.loads((folder/"robust-design.json").read_text())["selected"]
    orders=np.asarray(spec["band"])
    for name,selected in chosen.items():
        phi=np.deg2rad([0,selected["B"]+selected["witness_delta_B"],selected["C"]+selected["witness_delta_C"]])
        axes=np.column_stack([np.cos(phi),np.sin(phi)])
        harmonics=np.exp(1j*np.outer(phi,orders))
        projection=harmonics-axes@np.linalg.lstsq(axes,harmonics,rcond=None)[0]
        by_order=np.linalg.norm(projection,axis=0)
        assert abs(by_order.min()-selected["robust_min"])<1e-12
        assert abs(by_order[list(orders).index(selected["witness_order"])]-selected["robust_min"])<1e-12

    raw=read(folder/"robust-raw-example.csv")
    rows=read(folder/"robust-held-out.csv")
    rng=np.random.default_rng(spec["holdout_seed_first"])
    coeff=rng.uniform(.25,1.1,len(orders))*np.exp(1j*rng.uniform(-np.pi,np.pi,len(orders)))
    for name in chosen:
        block=[r for r in raw if r["layout"]==name]
        x=np.array([[float(r[k]) for k in ("A_um","B_um","C_um")] for r in block])
        th=2*np.pi*np.arange(len(x))/len(x)
        obs=2/len(x)*np.exp(-1j*np.outer(orders,th))@x
        for mode in ("nominal","calibrated"):
            result=next(r for r in rows if (int(r["seed"]),float(r["bound_deg"]),float(r["sigma_um"]),r["inversion"])==
                        (spec["holdout_seed_first"],spec["primary"]["jitter_bound_deg"],spec["primary"]["sigma_um"],mode))
            angles=(chosen[name]["B"],chosen[name]["C"]) if mode=="nominal" else (float(block[0]["actual_B"]),float(block[0]["actual_C"]))
            phi=np.deg2rad([0,*angles])
            estimate=np.array([np.linalg.solve(np.column_stack((np.exp(1j*k*phi),np.cos(phi),np.sin(phi))),y)[0]
                               for k,y in zip(orders,obs)])
            assert int(result["common_count"])==len(orders)
            shape_error=np.real(np.exp(1j*np.outer(th,orders))@(estimate-coeff))
            observed=float(np.sqrt(np.mean(shape_error**2)))
            assert abs(observed-float(result[name+"_common_rmse_um"]))<1e-12
            print(name,mode,format(observed,".9f"),"µm")
    for summary in read(folder/"robust-summary.csv"):
        group=[r for r in rows if all(r[k]==summary[k] for k in ("bound_deg","sigma_um","inversion"))]
        assert len(group)==len({r["seed"] for r in group})==48
        for measure,field,sign in (("gain","actual_min_gain",1),("rmse","common_rmse_um",-1)):
            delta=np.array([sign*(float(r["robust_"+field])-float(r["nominal_"+field])) for r in group])
            for outcome,mask in (("win",delta>1e-12),("loss",delta< -1e-12),("tie",abs(delta)<=1e-12)):
                assert sum(mask)==int(summary[measure+"_"+outcome])
    print("All 16 condition summaries and both geometric worst-case witnesses verified.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("evidence"))
    verify(parser.parse_args().out)
