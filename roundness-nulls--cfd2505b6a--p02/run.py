"""Inspect a layout, or reproduce all synthetic evidence from declared seeds."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from robust import run_robust
from model import (N, ORDERS, THETA, FLOOR, ZERO, TIE_TOL, candidates, geometry, invert,
                   profile, rank_condition, rms_profile, sense, transfer)

SEEDS = range(73100, 73124)
SIGMAS = (0., .06, .20)
JITTER = (0., .30)


def save_csv(path, fields, rows):
    with path.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(fields)
        writer.writerows(rows)


def compare(out):
    out.mkdir(parents=True, exist_ok=True)
    grid, chosen = candidates()
    save_csv(out/"angle-grid.csv", ["probe_B_deg","probe_C_deg","min_gain","weakest_orders"],
             ((a,b,gain," ".join(map(str,tied))) for a,b,gain,tied in grid))
    layouts = {"equal":[0,120,240], "near":[0,119,240], "offset":[0,110,245], "grid":chosen}
    spectrum_rows = []
    for name, angles in layouts.items():
        for k in range(1, 33):
            h = transfer(angles,[k])[0]
            condition = rank_condition(angles,k)
            spectrum_rows.append((name,k,h.real,h.imag,abs(h),None if abs(h)<ZERO else 1/abs(h),
                                  None if not np.isfinite(condition) else condition,
                                  "null" if abs(h)<ZERO else "weak" if abs(h)<FLOOR else "reported"))
    save_csv(out/"spectrum.csv",["layout","order","H_re","H_im","gain","inverse_gain",
                                 "matrix_condition","status"],spectrum_rows)
    # Two worlds with the same three raw channels: non-round with no motion,
    # or perfectly round with a fitted transverse translation at each sample.
    ph, axes, _ = geometry(layouts["equal"])
    world_a = np.cos(2*(THETA[:,None]+ph))
    motion_b, *_ = np.linalg.lstsq(axes,world_a.T,rcond=None)
    world_b = (axes@motion_b).T
    assert abs(world_a-world_b).max() < 1e-12
    save_csv(out/"null-witness.csv",["angle_deg","A_world1","B_world1","C_world1",
             "A_world2","B_world2","C_world2","world2_x_um","world2_y_um"],
             zip(np.rad2deg(THETA),*world_a.T,*world_b.T,*motion_b))
    rows, examples = [], []
    for seed in SEEDS:
        coeff, motion, normal, offsets = profile(seed)
        for sigma in SIGMAS:
            for jitter in JITTER:
                for name, angles in layouts.items():
                    actual = angles + jitter*offsets
                    raw = sense(actual, coeff, motion, normal, sigma)
                    estimate, keep = invert(angles, raw)
                    err = rms_profile(estimate[keep]-coeff[keep])
                    # Comparing all layouts on the intersection of reported modes.
                    common = np.isin(ORDERS, [3,6,9,12])
                    rows.append((name,seed,sigma,jitter,*actual[1:],sum(keep),sum(~keep),
                                 err,rms_profile(estimate[common]-coeff[common]),rms_profile(coeff[~keep])))
                    if name == "equal":
                        direct = (2/N)*np.fft.rfft(raw[:,0])[ORDERS]
                        rows.append(("single",seed,sigma,jitter,*actual[1:],len(ORDERS),0,
                                     rms_profile(direct-coeff),rms_profile(direct[common]-coeff[common]),0.))
                    if seed == SEEDS.start and sigma == .06 and jitter == .30:
                        for i in range(N):
                            examples.append((name,i,np.rad2deg(THETA[i]),*raw[i],*motion[i]))
    fields = ["layout","seed","sigma_um","jitter_bound_deg","actual_B_deg","actual_C_deg",
              "reported","rejected","reported_subspace_rmse_um","common_rmse_um","unmeasured_truth_rms_um"]
    save_csv(out/"held-out.csv",fields,rows)
    save_csv(out/"raw-example.csv",["layout","sample","angle_deg","A_um","B_um","C_um","x_um","y_um"],examples)
    summary = []
    for name in [*layouts,"single"]:
        for sigma in SIGMAS:
            for jitter in JITTER:
                group = np.array([r[6:] for r in rows if (r[0],r[2],r[3])==(name,sigma,jitter)])
                summary.append((name,sigma,jitter,int(group[0,0]),int(group[0,1]),*np.median(group[:,2:],axis=0),
                                np.quantile(group[:,2],.95)))
    save_csv(out/"summary.csv",["layout","sigma_um","jitter_bound_deg","reported","rejected",
                                "median_reported_rmse_um","median_common_rmse_um","median_unmeasured_truth_rms_um",
                                "p95_reported_rmse_um"],summary)
    paired = []
    for jitter in JITTER:
        errors = {name:{r[1]: r[8] for r in rows if (r[0],r[2],r[3])==(name,.06,jitter)
                  and r[6]==len(ORDERS)} for name in ("grid","offset")}
        assert all(set(v)==set(SEEDS) for v in errors.values())
        deltas = []
        for seed in SEEDS:
            grid_error, offset_error = errors["grid"][seed], errors["offset"][seed]
            change = offset_error-grid_error
            outcome = "win" if change>TIE_TOL else "loss" if change< -TIE_TOL else "tie"
            deltas.append(change)
            paired.append((seed,.06,jitter,grid_error,offset_error,change,outcome))
        if jitter==0:
            assert np.median(list(errors["grid"].values())) < np.median(list(errors["offset"].values()))
    save_csv(out/"paired-v2.csv",["seed","sigma_um","jitter_bound_deg","grid_rmse_um","offset_rmse_um",
                                 "improvement_um","grid_outcome"],paired)
    metrics = verify(chosen, out)
    print(json.dumps({"grid_layout":chosen,"grid_candidates":len(grid),"trial_rows":len(rows),**metrics},indent=2))


def verify(chosen, out):
    for a,b,k in ((120,240,2),(119,240,2),(60,200,5)):
        original = inspect(a,b,k,0.,73100)
        for delta in (-36000000000,36000000000):
            shifted = inspect(a+delta,b-delta,k,0.,73100)
            assert {kk:v for kk,v in shifted.items() if kk!="degrees"} == {
                kk:v for kk,v in original.items() if kk!="degrees"}
    grid,_ = candidates()
    assert sum(len(row[3])>1 for row in grid)==123
    assert all(row[3]==(8,10) for row in grid if abs(row[2]-max(x[2] for x in grid))<TIE_TOL)
    k = 5
    _, axes, w = geometry(chosen)
    phase = .77
    q = np.exp(1j*phase)
    p = np.deg2rad(chosen)
    pure = np.cos(k*(THETA[:,None]+p)+phase)
    measured = (2/N)*np.fft.rfft(pure @ w)[k]
    residual = abs(measured - q*transfer(chosen,[k])[0])
    assert residual < 1e-12
    assert max(abs(axes.T@w)) < 1e-12
    freq = np.exp(1j*k*p)
    mat = np.column_stack((freq,axes))
    coeff = np.array([q,.82-.63j,-.21+.44j])
    solution = np.linalg.lstsq(mat,mat@coeff,rcond=None)[0]
    assert max(abs(solution-coeff)) < 1e-12
    assert not np.isfinite(rank_condition([0,120,240],2))
    assert all(abs(transfer(layout,[1])[0])<ZERO for layout in (chosen,[0,110,245],[0,120,240]))
    near_h = abs(transfer([0,119,240],[2])[0])
    assert ZERO < near_h < FLOOR
    # Independent noise-only trials. RMS magnitude of a one-sided complex error
    # equals 2*sigma/sqrt(N)/|H| for independent equal-variance channels.
    rng = np.random.default_rng(912280)
    samples, noise_checks = [], []
    for layout in ([0,119,240],chosen,[0,120,240]):
        ph, _, weights = geometry(layout)
        order = 3 if layout == [0,120,240] else 2
        h = transfer(layout,[order])[0]
        sigma = .06
        observed = []
        for trial in range(512):
            e = rng.normal(0,sigma,(N,3))
            z = (2/N)*np.fft.rfft(e@weights)[order] / h
            observed.append(abs(z)**2)
            samples.append((*layout,order,trial,z.real,z.imag))
        predicted = 2*sigma/np.sqrt(N)/abs(h)
        ratio = np.sqrt(np.mean(observed))/predicted
        assert .90 < ratio < 1.10
        yield_row = (layout,order,float(abs(h)),float(predicted),float(ratio))
        noise_checks.append(yield_row)
    save_csv(out/"noise-trials.csv",["A_deg","B_deg","C_deg","order","trial","real_error_um","imag_error_um"],samples)
    checks = {"single_tone_transfer_residual":float(residual),
              "translation_leak":float(np.linalg.norm(axes.T@w)),
              "complex_lstsq_residual":float(max(abs(solution-coeff))),
              "near_order2_gain":float(near_h),"noise_rms_checks":noise_checks}
    (out/"checks.json").write_text(json.dumps(checks,indent=2)+"\n")
    return checks


def inspect(a,b,k,sigma,seed):
    degrees = [0,a,b]
    h = transfer(degrees,[k])[0]
    _,motion,normal,_ = profile(seed)
    ph,axes,w = geometry(degrees)
    true = np.exp(1j*.4)
    raw = np.cos(k*(THETA[:,None]+ph)+.4) + motion@axes.T + sigma*normal
    obs = (2/N)*np.fft.rfft(raw@w)[k]
    keep = abs(h) >= FLOOR
    cond = rank_condition(degrees,k)
    return {"degrees":degrees,"order":k,"single_sided_true_amplitude_um":1.,
            "gain":float(abs(h)),"status":"reported" if keep else ("null" if abs(h)<ZERO else "weak"),
            "matrix_condition":float(cond) if np.isfinite(cond) else None,
            "estimate_amplitude_um":float(abs(obs/h)) if keep else None,
            "estimate_phase_rad":float(np.angle(obs/h)) if keep else None,
            "complex_amplitude_error_um":float(abs(obs/h-true)) if keep else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    exp = sub.add_parser("experiment",help="recompute all tables and checks")
    exp.add_argument("--out",type=Path,default=Path("evidence"))
    one = sub.add_parser("inspect",help="run one single-harmonic synthetic measurement")
    one.add_argument("--angles",nargs=2,type=float,default=[120,240],metavar=("B","C"))
    one.add_argument("--order",type=int,choices=range(1,33),default=2)
    one.add_argument("--sigma",type=float,default=.06)
    one.add_argument("--seed",type=int,default=73100)
    args = parser.parse_args()
    if args.command=="experiment":
        compare(args.out)
        print(json.dumps(run_robust(args.out),indent=2))
    else:
        if not np.all(np.isfinite(args.angles)) or not np.isfinite(args.sigma) or args.sigma<0 or args.seed<0:
            parser.error("angles must be finite; sigma and seed must be nonnegative")
        try:
            print(json.dumps(inspect(*args.angles,args.order,args.sigma,args.seed),indent=2))
        except ValueError as e:
            parser.error(str(e))
