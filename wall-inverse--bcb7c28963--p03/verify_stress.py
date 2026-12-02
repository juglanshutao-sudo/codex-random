"""Recompute calibration outcomes from stress CSVs and audit sensitivities by differences."""
import argparse
from pathlib import Path

import numpy as np

from verify import load


def log_flux(k,c,h):
    b = .16*np.sqrt(np.pi*c*1e6/(3600*h*k))
    return np.log(k*np.sqrt(2)*b/.16/np.hypot(np.sinh(b),np.sin(b)))


def main(out):
    with np.load(out/"sensitivity_box.npz") as box:
        k, c = box["k"][:,None], box["c"][None,:]
        h = 1e-5
        jacobian = []
        for hours in (24,6):
            d_k = (log_flux(k*np.exp(h),c,hours)-log_flux(k*np.exp(-h),c,hours))/(2*h)
            d_c = (log_flux(k,c*np.exp(h),hours)-log_flux(k,c*np.exp(-h),hours))/(2*h)
            jacobian.append(np.stack([d_k,d_c],axis=-1))
        singular = np.linalg.svd(np.stack(jacobian,axis=-2)*(2/.06),compute_uv=False)
        np.testing.assert_allclose(singular[...,1],box["s_min"],rtol=1e-7)
        np.testing.assert_allclose(singular[...,0],box["s_max"],rtol=1e-7)
    truth = {"plaster":(.45,1.30),"masonry":(.90,1.80),"fiber":(.23,.85)}
    for row in load(out,"scale_symmetry"):
        raw = np.exp(log_flux(float(row["k"]),float(row["c"]),float(row["period_h"])))
        np.testing.assert_allclose(raw*float(row["sensor_gain"]),float(row["expected_flux"]),rtol=1e-12)
    full = load(out,"gain_readings")
    fits = load(out,"gain_fits")
    assert (len(full),len(fits))==(3072,576)
    data = {}
    for row in full:
        key=(row["sample"],int(row["replicate"]),row["scenario"])
        data.setdefault(key,[]).append(np.log(float(row["observed_flux"])))
    hours = [24]*4+[6]*4
    maps = np.stack([log_flux(k,c,period) for period in hours])
    prediction = log_flux(k,c,3)
    stats = {}
    for row in fits:
        sample,rep,scenario = row["sample"],int(row["replicate"]),row["scenario"]
        mode = row["strategy"]
        y = np.array(data[sample,rep,scenario])
        residual = y[:,None,None]-maps
        tr = y - np.array([log_flux(*truth[sample],p) for p in hours])
        # Sufficient statistics including the independent reference as a ninth observation of log gain.
        def objective(r):
            weight = 1/.06**2
            a,b = weight*np.sum(r*r,axis=0), weight*np.sum(r,axis=0)
            precision = 8*weight
            if mode == "fixed":
                return a
            if mode == "reference":
                c_ref=float(row["reference_log_gain"])
                a += (c_ref/.025)**2
                b += c_ref/.025**2
                precision += 1/.025**2
            return a-b*b/precision
        score = objective(residual)
        delta_true=objective(tr)-score.min()
        mask = score-score.min() <= 5.991
        low,high = prediction[mask].min(),prediction[mask].max()
        actual=[delta_true,mask.mean(),np.exp(low),np.exp(high)]
        np.testing.assert_allclose(actual,[float(row[s]) for s in ("delta_true","area","lower_3h","upper_3h")],
                                   atol=1e-8)
        truth_hit,forecast_hit = int(delta_true<=5.991),int(low<=log_flux(*truth[sample],3)<=high)
        assert (truth_hit,forecast_hit)==(int(row["truth_hit"]),int(row["prediction_hit"]))
        stats.setdefault((sample,scenario,mode),[]).append((truth_hit,forecast_hit))
    for row in load(out,"gain_summary"):
        hits = np.sum(stats[row['sample'],row['scenario'],row['strategy']],axis=0)
        np.testing.assert_array_equal(hits,[int(row['truth_hits']),int(row['prediction_hits'])])
    print("Verified 576 gain fits from raw stress amplitudes, 105 symmetry cases and all 25921 Jacobians.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path("results"))
    main(p.parse_args().out)
