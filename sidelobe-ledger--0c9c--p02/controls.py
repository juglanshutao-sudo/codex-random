"""Negative controls. A single stored observation is scored against alias alternatives."""
import numpy as np

from imaging import N, baselines, beams, clean, extract, observe, score, visibility


def alias_witness(data, sigma, seed):
    uv, truth, _, dirty, reconstruction, catalogs, observed = data
    alt = [(y,(x+N//2)%N) for y,x in truth]
    fluxes = [1.,.21][:len(truth)]
    alternate_dirty, alternate_vis = observe(uv,alt,fluxes,sigma,seed)
    truth_vis = visibility(uv,truth,fluxes)
    other_vis = visibility(uv,alt,fluxes)
    result=dict(displacement_px=N//2, same_noise_seed=seed,
                noiseless_visibility_difference=float(np.max(abs(truth_vis-other_vis))),
                observed_visibility_difference=float(np.max(abs(observed-alternate_vis))),
                dirty_difference=float(np.max(abs(dirty-alternate_dirty))), worlds=[])
    # Simulations differ at roundoff; give each catalogue the very same input bits.
    for sky, positions in (("as_generated",truth),("half_period_shift",alt)):
        record={"sky":sky,"truth_yx":positions,"methods":{}}
        for method,cat in catalogs.items():
            sources,false=score(positions,fluxes,cat)
            record["methods"][method]=dict(
                catalog=[dict(yx=[int(y),int(x)],peak_jy=flux) for (y,x),flux in cat],
                matched=[bool(s[0]) for s in sources], false_peaks=false)
        result["worlds"].append(record)
    return result


def noise_controls(seeds, counts, sigma):
    rows=[]
    for count in counts:
        for seed in seeds:
            uv=baselines(count,seed)
            psf,restoring=beams(uv)
            dirty,_=observe(uv,[(0,0)],[0.],sigma,seed)
            restored=clean(dirty,psf,restoring,3*sigma).restored
            for method,im in (("dirty",dirty),("clean",restored)):
                rows.append(dict(pairs=count,seed=seed,sigma=sigma,method=method,
                                 image_rms_jy=float(np.mean(im**2)**.5),
                                 reported_peaks=len(extract(im,sigma))))
    return rows
