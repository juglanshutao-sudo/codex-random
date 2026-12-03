"""Reproduce the paired design experiment or fit one pair of sensor traces."""
import argparse
import csv
import json
from pathlib import Path
import sys
import numpy as np
from scipy.stats import binomtest
from thermal import Slab, validate
from inverse import CUT, diagnose
from v0 import plateau


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n")


def forward_tests(c):
    r,b,q = c["R_m2K_W"],c["B_m2K_W"],c["flux_W_m2"]
    x = c["cross_probes_m"]
    solvers = [Slab(c,n,x,c["times_s"]) for n in (6,12,24,48)]
    traces = [m.response(r,b,q) for m in solvers]
    grid = [float(np.max(abs(y-traces[-1]))) for y in traces[:-1]]
    short = Slab(c,24,x,[120.])
    time = [float(np.max(abs(short.backward_euler(r,b,q,dt,120.)-short.response(r,b,q))))
            for dt in (4.,2.,1.)]
    long = Slab(c,12,x,[1e8])
    steady = {str(rv):float(np.max(abs(long.response(rv,b,q)-plateau(c,x,rv,b,q))))
              for rv in (0.,r)}
    return dict(per_layer_n=[6,12,24], reference_n=48, max_grid_errors_K=grid,
                dt_s=[4,2,1], at_s=120, max_time_errors_K=time,
                equilibrium_error_K=steady, max_balance_error_W_m2=float(np.max(
                    np.abs(solvers[1].balance(r,b,q)))))


def calibration(c):
    q,r,b = c["flux_W_m2"],c["R_m2K_W"],c["B_m2K_W"]
    x = c["cross_probes_m"]
    bias = np.array([0.22,-0.06])

    def recover(temp, q_fit, cfg):
        corrected = (temp-plateau(cfg,x,0.,0.,q_fit))/q_fit
        return [float(corrected[0]-corrected[1]), float(corrected[1])]

    clean = plateau(c,x,r,b,q)
    lower = plateau(c,x,r,b,q/2)
    rows = []
    for label, temps, qfit, cfg in [
        ("nominal",clean,q,c),
        ("one_flux_with_offsets",clean+bias,q,c),
        ("two_flux_slope",(clean+bias)-(lower+bias),q/2,c),
        ("k1_assumed_10pct_high",clean,q,dict(c,conductivity_W_mK=[
            1.1*c["conductivity_W_mK"][0],c["conductivity_W_mK"][1]])),
        ("q_assumed_5pct_high",clean,1.05*q,c)]:
        result = recover(temps,qfit,cfg)
        rows.append(dict(case=label,q_fit_W_m2=qfit,probe1_input_K=temps[0],probe2_input_K=temps[1],
                         R_fit_m2K_W=result[0],B_fit_m2K_W=result[1],R_error_m2K_W=result[0]-r))
    return rows


def trace_rows(times, y):
    return [dict(time_s=t,probe1_K=a,probe2_K=b) for t,(a,b) in zip(times,y)]


def surface(out, key, c, result, profile, cost, design_extent=0.):
    # Uniform wide view for the ridge; add a locally refined window around the estimate.
    reference = result["R_fit_m2K_W"] or 0.
    bref = result["B_fit_m2K_W"] or result["R_plus_B_fit_m2K_W"] or 0.
    scale = c["sigma_K"]/c["flux_W_m2"]
    far = max(design_extent,reference,bref,scale)*1.25
    rs = np.unique(np.r_[np.linspace(0,min(c["R_search_max"],far),45),
                         np.clip(reference+np.linspace(-3,3,29)*scale,0,c["R_search_max"])])
    bs = np.unique(np.r_[np.linspace(0,far,45),np.maximum(0,bref+np.linspace(-3,3,29)*scale)])
    rows = [dict(R_m2K_W=r,B_m2K_W=b,delta_chi2=cost(r,b)-result["minimum_chi2"])
            for r in rs for b in bs]
    write_csv(out/(key+"_surface.csv"),rows)
    # Sample intersections exactly, even when the confidence band is very narrow.
    axis = np.unique(np.r_[rs,np.linspace(0,c["R_search_max"],100),
                           result["low_m2K_W"],result["high_m2K_W"],reference])
    write_csv(out/(key+"_profile.csv"),[
        dict(R_m2K_W=v,best_B_m2K_W=profile(v)[1],delta_chi2=profile(v)[0]-result["minimum_chi2"])
        for v in axis])


def run(c,out):
    write_json(out/"config.json",c)
    checks = forward_tests(c)
    write_json(out/"solver_checks.json",checks)
    write_csv(out/"calibration.csv",calibration(c))
    rng = np.random.default_rng(c["seed"])
    errors = rng.normal(size=(c["repeats"],len(c["times_s"]),2))*c["sigma_K"]
    observations, fits, summary = [],[],[]
    r,b = c["R_m2K_W"],c["B_m2K_W"]
    for regime,q in [("design",c["flux_W_m2"]),("weak",c["weak_flux_W_m2"])]:
        for side in ("same","cross"):
            x = c[side+"_probes_m"]
            truth = Slab(c,c["truth_cells_per_layer"],x,c["times_s"])
            model = Slab(c,c["cells_per_layer"],x,c["times_s"])
            for stage in ("plateau","transient"):
                key = side+"_"+stage
                if stage=="plateau":
                    signal = np.broadcast_to(plateau(c,x,r,b,q),errors.shape[1:])
                else:
                    signal = truth.response(r,b,q)
                group = []
                for rep,noise in enumerate(errors):
                    y = signal+noise
                    res,profile,cost = diagnose(c,model,x,y,q,stage,side)
                    # Membership from the likelihood at truth, independent of endpoint labels.
                    covered = int(profile(r)[0]-res["minimum_chi2"]<=CUT)
                    row = dict(regime=regime,side=side,stage=stage,replicate=rep,
                               covers_truth=covered,**res)
                    fits.append(row)
                    group.append(row)
                    for i,(temp,mu) in enumerate(zip(y,signal)):
                        observations.append(dict(regime=regime,side=side,stage=stage,replicate=rep,
                            index=i,time_s=c["times_s"][i] if stage=="transient" else "",
                            probe1_K=temp[0],probe2_K=temp[1],true1_K=mu[0],true2_K=mu[1]))
                    if rep == 0 and regime == "design":
                        surface(out,key,c,res,profile,cost,design_extent=r+b)
                        if key=="cross_transient":
                            write_csv(out/"sample_trace.csv",trace_rows(c["times_s"],y))
                widths = [v["width_m2K_W"] for v in group if v["finite_endpoints"]]
                n = len(group)
                ncover = sum(v["covers_truth"] for v in group)
                wilson = binomtest(ncover,n).proportion_ci(method="wilson")
                summary.append(dict(regime=regime,side=side,stage=stage,n=n,signal_qR_over_sigma=q*r/c["sigma_K"],
                    covers=ncover,coverage=ncover/n,coverage_wilson_low=wilson.low,coverage_wilson_high=wilson.high,
                    closed=len(widths),finite_rate=len(widths)/n,
                    median_closed_width_m2K_W=float(np.median(widths)) if widths else None))
    write_csv(out/"observations.csv",observations)
    write_csv(out/"fits.csv",fits)
    write_csv(out/"design_comparison.csv",summary)
    x = c["same_probes_m"]
    model = Slab(c,c["truth_cells_per_layer"],x,c["times_s"])
    first = model.response(r,b,c["flux_W_m2"])
    alt = model.response(r+b/2,b/2,c["flux_W_m2"])
    write_csv(out/"equivalent_pair_traces.csv",[
        dict(time_s=t,first_probe1_K=v[0],first_probe2_K=v[1],second_probe1_K=w[0],second_probe2_K=w[1])
        for t,v,w in zip(c["times_s"],first,alt)])
    from figures import render
    render(out)
    for row in summary:
        print(row["regime"],row["side"],row["stage"],"coverage",row["covers"],"/",row["n"],
              "two endpoints",row["closed"],"median width",row["median_closed_width_m2K_W"])


def observation_units(rows, stage):
    """Use one equal-weight plateau mean per independently identified acquisition."""
    y = np.array([[float(row["probe1_K"]),float(row["probe2_K"])] for row in rows])
    if not np.isfinite(y).all():
        raise ValueError("probe temperatures must be finite")
    if "unit_id" not in rows[0]:
        design = dict(noise_model="independent_rows",raw_rows=len(y),independent_units=len(y),
                      sigma_definition="standard deviation of each probe's independent reading")
        if stage == "plateau" and len(np.unique(y,axis=0)) < len(y):
            design["repeated_pairs_note"] = ("Some temperature pairs are identical. Width assumes independent rows. "
                "Give rows from the same acquisition a shared unit_id and specify sigma_K for each unit mean.")
        return y, design
    if stage != "plateau":
        raise ValueError("unit_id block means require equilibrium observations (--stage plateau)")
    groups = {}
    for row,reading in zip(rows,y):
        label = (row.get("unit_id") or "").strip()
        if not label:
            raise ValueError("each plateau row requires a nonempty unit_id")
        groups.setdefault(label,[]).append(reading)
    records = [dict(unit_id=label,rows=len(readings),mean_K=np.mean(readings,axis=0).tolist())
               for label,readings in groups.items()]
    return np.array([group["mean_K"] for group in records]), dict(
        noise_model="independent_unit_means",raw_rows=len(rows),independent_units=len(records),
        sigma_definition="standard deviation of each probe's independent unit mean",groups=records)


def fit_trace(c,args,out):
    with args.fit.open(newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("need paired probe observations")
    if args.stage == "transient":
        c = dict(c,times_s=[float(v["time_s"]) for v in rows])
    validate(c,side=args.side,times_required=args.stage=="transient")
    y,design = observation_units(rows,args.stage)
    x = c[args.side+"_probes_m"]
    m = Slab(c,c["cells_per_layer"],x,c["times_s"]) if args.stage == "transient" else None
    res,profile,cost = diagnose(c,m,x,y,c["flux_W_m2"],args.stage,args.side)
    write_json(out/"fit.json",dict(units="m²·K/W",side=args.side,stage=args.stage,measurement=design,**res))
    surface(out,"fit",c,res,profile,cost)
    print((out/"fit.json").read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,default=Path("example.json"))
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--fit",type=Path,help="CSV: probe1_K, probe2_K; transient time_s; optional plateau unit_id groups rows from the same acquisition")
    parser.add_argument("--side",choices=("same","cross"),default="cross")
    parser.add_argument("--stage",choices=("plateau","transient"),default="transient")
    args = parser.parse_args()
    try:
        c = json.loads(args.config.read_text())
        args.out.mkdir(exist_ok=True,parents=True)
        if args.fit:
            fit_trace(c,args,args.out)
        else:
            validate(c)
            run(c,args.out)
    except (ValueError,KeyError,TypeError,OSError) as e:
        sys.exit(f"Input or fit error: {e}")


if __name__ == "__main__":
    main()
