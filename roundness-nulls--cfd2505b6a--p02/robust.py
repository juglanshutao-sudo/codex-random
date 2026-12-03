"""Compare geometry-only design criteria on separately seeded installation errors."""
import csv
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
from model import ORDERS, FLOOR, profile, transfer, sense, invert, rms_profile

PROTOCOL_PATH = Path(__file__).with_name("robust-protocol.json")


def write_dicts(path, rows):
    with path.open("w", newline="") as stream:
        out = csv.DictWriter(stream, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)


def design(spec):
    """Only geometry enters either objective. Each mounting is assumed known for H."""
    offsets = list(itertools.product(spec["design_delta_B_deg"],spec["design_delta_C_deg"]))
    def axis(bounds):
        lo, hi, step = bounds
        return range(lo, hi+1, step)
    rows = []
    for b,c in itertools.product(axis(spec["design_B_deg"]),axis(spec["design_C_deg"])):
        nominal = abs(transfer([0,b,c],ORDERS))
        gains = np.array([abs(transfer([0,b+db,c+dc],ORDERS)) for db,dc in offsets])
        weakest = float(np.min(gains))
        di, oi = np.argwhere(gains<=weakest+spec["paired_tie_tolerance"])[0]
        db,dc = offsets[di]
        rows.append(dict(B=b,C=c,nominal_min=float(nominal.min()),robust_min=weakest,
                         witness_delta_B=db,witness_delta_C=dc,witness_order=int(ORDERS[oi])))
    chosen = {}
    for policy in ("nominal","robust"):
        score = policy+"_min"
        best = max(row[score] for row in rows)
        chosen[policy] = next(row for row in rows if row[score]>=best-spec["paired_tie_tolerance"])
    return rows,chosen


def counts(values,tol):
    a = np.asarray(values)
    return {"win":int((a>tol).sum()),"tie":int((abs(a)<=tol).sum()),"loss":int((a< -tol).sum())}


def run_robust(out):
    out.mkdir(exist_ok=True,parents=True)
    spec = json.loads(PROTOCOL_PATH.read_text())
    assert np.array_equal(spec["band"],ORDERS)
    search, chosen = design(spec)
    write_dicts(out/"robust-grid.csv",search)
    rows, raw_witness, states = [], [], []
    bounds = spec["holdout_jitter_bounds_deg"]
    sigmas = spec["holdout_sigma_um"]
    first,last = spec["holdout_seed_first"],spec["holdout_seed_last"]
    modes = ("nominal","calibrated")
    names = ("nominal","robust")
    for seed in range(first,last+1):
        coeff, motion, normals, unit_offset = profile(seed)
        for bound,sigma in itertools.product(bounds,sigmas):
            delta = unit_offset*bound
            if bound:
                assert all(v not in spec["design_delta_B_deg"] for v in delta[1:])
            geometry = {}
            recovered = {}
            for name in names:
                nominal = np.array([0,chosen[name]["B"],chosen[name]["C"]],float)
                actual = nominal+delta
                gains = abs(transfer(actual,ORDERS))
                limiting = ORDERS[gains <= gains.min()+spec["paired_tie_tolerance"]].tolist()
                geometry[name] = (float(gains.min()), limiting,
                                  int(sum(gains>=FLOOR)))
                raw = sense(actual,coeff,motion,normals,sigma)
                recovered[name] = {mode:invert(angles,raw) for mode,angles in zip(modes,(nominal,actual))}
                if seed==first and bound==spec["primary"]["jitter_bound_deg"] and sigma==spec["primary"]["sigma_um"]:
                    for i, sample in enumerate(raw):
                        raw_witness.append(dict(layout=name,sample=i,actual_B=actual[1],actual_C=actual[2],
                                                A_um=sample[0],B_um=sample[1],C_um=sample[2]))
            state = dict(seed=seed,bound=bound,sigma=sigma,delta=list(delta[1:]),geometry={},inversion={})
            for name in names:
                gain,k,available = geometry[name]
                state["geometry"][name] = dict(gain=gain,k=k,observable=available)
            for mode in modes:
                common = recovered["nominal"][mode][1] & recovered["robust"][mode][1]
                assert common.any()
                record = dict(seed=seed,bound_deg=bound,sigma_um=sigma,delta_B=float(delta[1]),
                              delta_C=float(delta[2]),inversion=mode,common_count=int(sum(common)))
                state["inversion"][mode] = dict(common=int(sum(common)))
                for name in names:
                    gain,weakest,available = geometry[name]
                    estimate,keep = recovered[name][mode]
                    rmse = rms_profile(estimate[common]-coeff[common])
                    record.update({name+"_actual_min_gain":gain,name+"_actual_weakest":" ".join(map(str,weakest)),
                                   name+"_actual_observable":available,name+"_reported":int(sum(keep)),
                                   name+"_common_rmse_um":rmse})
                    state["inversion"][mode][name] = dict(reported=int(sum(keep)),rmse=rmse)
                rows.append(record)
            states.append(state)
    write_dicts(out/"robust-held-out.csv",rows)
    write_dicts(out/"robust-raw-example.csv",raw_witness)
    summary = []
    tol = spec["paired_tie_tolerance"]
    for bound,sigma,mode in itertools.product(bounds,sigmas,modes):
        group = [r for r in rows if (r["bound_deg"],r["sigma_um"],r["inversion"])==(bound,sigma,mode)]
        def col(key):
            return np.array([r[key] for r in group])
        dn = col("nominal_common_rmse_um")
        dr = col("robust_common_rmse_um")
        gn = col("nominal_actual_min_gain")
        gr = col("robust_actual_min_gain")
        pair = dict(bound_deg=bound,sigma_um=sigma,inversion=mode,count=len(group),
                    nominal_min_gain_observed=float(gn.min()),robust_min_gain_observed=float(gr.min()),
                    nominal_median_gain=float(np.median(gn)),robust_median_gain=float(np.median(gr)),
                    nominal_median_rmse_um=float(np.median(dn)),robust_median_rmse_um=float(np.median(dr)),
                    median_paired_rmse_change_um=float(np.median(dn-dr)),
                    nominal_min_reported=int(col("nominal_reported").min()),
                    robust_min_reported=int(col("robust_reported").min()),min_common=int(col("common_count").min()))
        for key,values in (("gain",gr-gn),("rmse",dn-dr)):
            for sign,count in counts(values,tol).items():
                pair[key+"_"+sign]=count
        summary.append(pair)
    write_dicts(out/"robust-summary.csv",summary)
    # Classic script intentionally allows opening the local replay without a web server.
    replay = dict(layouts=chosen,bounds=bounds,sigmas=sigmas,first=first,last=last,
                  states=states,summary=summary)
    (out/"robust-replay.js").write_text("const robustReplay = "+json.dumps(replay,separators=(",",":"))+";\n")
    meta = dict(protocol_sha256=hashlib.sha256(PROTOCOL_PATH.read_bytes()).hexdigest(), candidates=len(search),
                design_perturbations=len(spec["design_delta_B_deg"])*len(spec["design_delta_C_deg"]),
                held_out_rows=len(rows),paired_profiles=last-first+1,selected=chosen)
    (out/"robust-design.json").write_text(json.dumps(meta,indent=2)+"\n")
    return meta
