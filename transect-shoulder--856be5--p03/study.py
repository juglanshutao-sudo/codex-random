"""Reproducible paired experiments and machine-readable outputs."""
import csv
import json
from itertools import product
from math import sqrt
from pathlib import Path

import numpy as np

from model import Survey, fit, half_width, observed_loglik, simulate


def save_csv(path, fields, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(fields)
        writer.writerows(rows)


def table(path, rows):
    fields = list(rows[0])
    save_csv(path, fields, ([row[field] for field in fields] for row in rows))


def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def survey_demo(survey, seed, out):
    x, y, p, hit = simulate(survey, seed)
    observations = abs(y[hit])
    result = fit(observations, survey.length, survey.width)
    out.mkdir(parents=True, exist_ok=True)
    save_csv(out/'population.csv', ['x_km','signed_y_m','p_detect','detected'],
             zip(x,y,p,hit.astype(int)))
    save_csv(out/'detections.csv', ['x_km','distance_m'], zip(x[hit], observations))
    fit_scale = result['sigma_m']
    if result['status'] == 'flat':
        fit_scale = float('inf')
    distances = np.linspace(0, survey.width, 101)
    curve = [dict(distance_m=float(d), truth_p=float(survey.g0*np.exp(-0.5*(d/survey.sigma)**2)),
                  cdc_assuming_g0_one=float(np.exp(-0.5*(d/fit_scale)**2)) if fit_scale else None)
             for d in distances]
    table(out/'curve.csv', curve)
    save_json(out/'survey.json', dict(parameters=vars(survey),seed=seed,population=len(x),fit=result))
    from figures import survey_figure
    survey_figure(out, survey, x, y, hit, result, curve)
    return result


def difference_interval(delta):
    if len(delta) < 2:
        return (None, None, None)
    mean = float(np.mean(delta))
    margin = 1.96*float(np.std(delta,ddof=1))/sqrt(len(delta))
    return mean, mean-margin, mean+margin


def experiments(out, repeats=400, start=73000):
    if repeats < 2 or start < 0:
        raise ValueError('repeats must be ≥2 and seed must be nonnegative')
    out.mkdir(parents=True,exist_ok=True)
    rows, summary = [], []
    for length, sigma, g0 in product((1,80),(50,130),(1,.65)):
        survey = Survey(length=length,sigma=sigma,g0=g0)
        group = []
        for seed in range(start,start+repeats):
            _, y, _, hit = simulate(survey,seed)
            result = fit(abs(y[hit]),length,survey.width)
            group.append(dict(length_km=length,sigma_true_m=sigma,g0=g0,seed=seed,
                              population=len(y),**result))
        rows.extend(group)
        n = np.array([r['n'] for r in group])
        raw = np.array([r['strip_per_km2'] for r in group])
        corrected = np.array([r['corrected_per_km2'] for r in group],dtype=float)
        estimable = np.isfinite(corrected)
        eligible = estimable & (n >= 3)
        expected = 2 * length * survey.density * g0 * half_width(survey.width,sigma)/1000
        pair = abs(raw[eligible]-survey.density)-abs(corrected[eligible]-survey.density)
        avg, lo, hi = difference_interval(pair)
        metrics = dict(length_km=length,sigma_true_m=sigma,g0=g0,reps=repeats,
                       expected_n=expected,mean_n=float(n.mean()),
                       count_z=(float(n.mean())-expected)/sqrt(expected/repeats),
                       empty_rate=float(np.mean(n==0)),
                       flat_rate=sum(r['status']=='flat' for r in group)/repeats,
                       shape_unidentified_rate=sum(r['status'] in ('empty','all_center') for r in group)/repeats,
                       density_undefined_rate=float(np.mean(~estimable)),
                       n_lte2=int(np.sum(n<=2)),eligible=int(eligible.sum()),
                       paired_mae_gain=avg,mc_lo95=lo,mc_hi95=hi)
        for name, values in [('strip',raw),('corrected',corrected[estimable])]:
            metrics[name+'_mean'] = float(values.mean())
            metrics[name+'_rel_bias'] = float(values.mean()/survey.density-1)
            metrics[name+'_rmse'] = sqrt(float(np.mean((values-survey.density)**2)))
            metrics[name+'_median_abs_error'] = float(np.median(abs(values-survey.density)))
        summary.append(metrics)
    table(out/'replicates.csv',rows)
    table(out/'summary.csv',summary)
    witness = Survey()
    _, y, _, hit = simulate(witness,start)
    observed = abs(y[hit])
    ridge = []
    for density in (19.5,24,30,39,60):
        s = Survey(density=density,g0=19.5/density)
        ridge.append(dict(density_per_km2=density,g0=s.g0,product=density*s.g0,
                          n=len(observed),loglik=observed_loglik(observed,s)))
    table(out/'ridge.csv',ridge)
    save_csv(out/'single_hit.csv',['distance_m','corrected_per_km2'],
             ((y, fit([y],1,100)['corrected_per_km2']) for y in (10,1,.1,.01)))
    save_json(out/'config.json',dict(seed_first=start,repeats=repeats, density_per_km2=30,
              width_m=100,length_km=[1,80],sigma_m=[50,130],g0=[1,.65],generator='NumPy PCG64'))
    from figures import study_figure
    study_figure(out,rows)
    return summary
