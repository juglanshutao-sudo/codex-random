"""Frozen fixed-design study. Run edge_slope.py study --out DIR."""
import csv
import json
import math
from pathlib import Path

import numpy as np

from slope import DesignError, curve, derivative, design_curve, local, risk, secant

SPARSITY = (1., .8, .55)
NOISE = (0., .005, .02, .08, .25)
BANDS = (("k5", {"k":5}), ("k9", {"k":9}), ("k15", {"k":15}), ("h.30", {"radius":.30}))
TARGETS = (.5, 1.)
SEED = 20261202
DRAWS = 8192


def csv_out(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def direct_refits(x, t, rule, method, responses):
    """Solve the original WLS problem for many complete y vectors in one call."""
    if method == "secant":
        sites = np.unique(x)
        if t == sites.min():
            a, b = sites[:2]
        elif t == sites.max():
            a, b = sites[-2:]
        else:
            a, b = max(sites[sites<t]), min(sites[sites>t])
        return (responses[:, x==b].mean(axis=1) - responses[:, x==a].mean(axis=1))/(b-a)
    p = int(method[-1])
    d = x-t
    h = rule.get("radius")
    if h is None:
        h = sorted(abs(d))[rule["k"]-1]
    mask = abs(d) < h
    # Physical coordinates and a full multi-response LS solve, independent of
    # slope.py's scaled SVD row. Use W^{1/2} on BOTH sides of the problem.
    root = (1-(abs(d[mask])/h)**3)**1.5
    matrix = np.column_stack([d[mask]**j for j in range(p+1)])*root[:,None]
    y = responses[:,mask].T*root[:,None]
    return np.linalg.lstsq(matrix, y, rcond=None)[0][1]


def failures():
    out = []
    def expect(label, x, t, p, rule):
        try:
            local(x,t,p,**rule)
        except DesignError as error:
            out.append(dict(case=label, result="rejected", details=str(error)))
        else:
            raise AssertionError(label)
    expect("tricube-zero-tie",[0,1,2],1,2,{"k":3})
    expect("duplicate-zero-radius",[1,1,1,1],1,1,{"k":3})
    expect("outside-domain",[0,.5,1],1.01,1,{"k":3})
    expect("nonfinite-x",[0,np.nan,1],.5,1,{"k":3})
    expect("condition-limit",[0,1e-7,2e-7,1],0,2,{"radius":.9})
    x = design_curve(.55)
    fit = local(x,1,2,k=9)
    undefined = risk(fit,np.ones_like(x),0.,.08)["sign_error"] is None
    assert undefined
    out.append(dict(case="flat-truth",result="undefined direction",details="|true slope| < 1e-8"))
    altered = curve(x).copy()
    altered[-1] -= .15
    out.append(dict(case="one contaminated endpoint",result="outside Gaussian experiment",
                    details=f"single endpoint offset -0.15: clean={fit.estimate(curve(x)):.8f}, contaminated={fit.estimate(altered):.8f}, true=0.24"))
    return out


def run(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows, weights, raw = [], [], []
    rng = np.random.Generator(np.random.PCG64(SEED))
    for a in SPARSITY:
        x = design_curve(a)
        f = curve(x)
        z = rng.standard_normal((DRAWS,len(x)))
        for j, xi in enumerate(x):
            raw.append(dict(a=a,index=j,x=xi,truth=f[j],first_standard_noise=z[0,j],
                            first_y_sigma_008=f[j]+.08*z[0,j]))
        for t in TARGETS:
            truth = derivative(t)
            for band, rule in BANDS:
                fits = (local(x,t,1,**rule),local(x,t,2,**rule),secant(x,t))
                for fit in fits:
                    meta = dict(a=a,target=t,band=band,method=fit.method)
                    for j, (ki,wi) in enumerate(zip(fit.kernel,fit.weights)):
                        weights.append(dict(**meta,index=j,x=x[j],kernel=ki,derivative_weight=wi))
                    for sigma in NOISE:
                        m = risk(fit, f, truth, sigma)
                        responses = f + sigma*z
                        estimates = direct_refits(x,t,rule,fit.method,responses)
                        errors = np.sign(truth)*estimates
                        errors_mass = float((errors<0).sum()+.5*(errors==0).sum())
                        p = m["sign_error"]
                        margin = max(5*math.sqrt(p*(1-p)/DRAWS),5/DRAWS)
                        rows.append(dict(**meta,sigma=sigma,model_radius=fit.radius,
                                         positive_sites=int(np.count_nonzero(fit.kernel)),rank=fit.rank,
                                         condition=fit.condition,gain=fit.gain,truth_derivative=truth,**m,
                                         draws=DRAWS,wrong_sign_mass=errors_mass,mc_sign_error=errors_mass/DRAWS,
                                         mc_mean=float(estimates.mean()),
                                         mc_mse=float(np.mean((estimates-truth)**2)),
                                         mc_oracle_bias=float(np.mean(estimates-m["bias"]-truth)),
                                         mc_sign_tolerance=margin,
                                         mc_check=abs(errors_mass/DRAWS-p)<=margin))
    csv_out(out/"results.csv",rows)
    csv_out(out/"observations.csv",raw)
    csv_out(out/"weights.csv",weights)
    csv_out(out/"failure-cases.csv",failures())
    base = [r for r in rows if r['a']==.55 and r['target']==1 and r['band']=='k9']
    def picked(method,sigma):
        return next(r for r in base if r['method']==method and r['sigma']==sigma)
    small, large = .005,.25
    summary = dict(seed=SEED,generator="NumPy PCG64, Generator.standard_normal",draws=DRAWS,
                   design_count=len(SPARSITY), cells=len(rows),
                   sign_checks_passed=sum(bool(r["mc_check"]) for r in rows),
                   max_sign_error_difference=max(abs(r["mc_sign_error"]-r["sign_error"]) for r in rows),
                   quadratic_better_low=picked('local-2',small)['mse']<picked('local-1',small)['mse'],
                   linear_better_high=picked('local-1',large)['mse']<picked('local-2',large)['mse'])
    summary["post_review_sparse_endpoint_iid_crossover_sigma"] = boundary_comparison(base,out)
    (out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    return summary


def boundary_comparison(primary, out):
    """Post-registration sensitivity analysis requested in independent review."""
    linear = next(r for r in primary if r["sigma"]==0 and r["method"]=="local-1")
    quad = next(r for r in primary if r["sigma"]==0 and r["method"]=="local-2")
    cross = math.sqrt((linear["bias"]**2-quad["bias"]**2)/(quad["gain"]**2-linear["gain"]**2))
    rows = []
    x = design_curve(.55)
    offsets = np.random.default_rng(479).normal(size=(1024,1))
    responses = curve(x)[None,:]+.25*offsets
    for r in primary:
        if r["sigma"]!=.25:
            continue
        estimates = direct_refits(x,1.,{"k":9},r["method"],responses)
        empirical = float(np.mean((estimates-derivative(1.))**2))
        rows.append(dict(method=r["method"],sigma=.25,rho=1.,draws=1024,seed=479,
                         iid_mse=r["mse"],common_shift_analytic_mse=r["bias"]**2,
                         common_shift_mc_mse=empirical))
    csv_out(out/"common-shift.csv",rows)
    return cross
