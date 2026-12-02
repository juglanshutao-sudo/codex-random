"""Expanding-window evaluation of paired recursive forecasts on observed outcomes."""
from collections import defaultdict
import math
import numpy as np
from model import fit, forecast
from series import HOUR


def scores(rows):
    out = {"n": len(rows)}
    for method in ("forecast", "weekly"):
        error = np.array([r[method]-r["actual"] for r in rows])
        out[method] = (dict(mae=float(np.abs(error).mean()), rmse=float(np.sqrt((error**2).mean())),
                            bias=float(error.mean())) if len(error) else
                       dict(mae=None, rmse=None, bias=None))
    return out


def backtest(series, folds, step, horizon):
    if min(folds, step, horizon) < 1 or step < horizon:
        raise ValueError("folds and horizon must be positive; step must cover the horizon")
    start = len(series.values) - horizon - (folds-1)*step
    if start < 1:
        raise ValueError("series too short for the requested origins")
    rows = []
    by_origin, by_lead = {}, defaultdict(list)
    for i in range(folds):
        cut = start+i*step
        model = fit(series.start, series.values[:cut])
        origin = model.last.isoformat(timespec="minutes")
        obs = series.values[cut:cut+horizon]
        paired = []
        for k, pred in enumerate(forecast(model, horizon)):
            row = dict(origin=origin, **pred, actual=None if math.isnan(obs[k]) else int(obs[k]))
            rows.append(row)
            if row["actual"] is not None:
                paired.append(row)
                by_lead[row["lead"]].append(row)
        by_origin[origin] = scores(paired)
    overall = scores([r for r in rows if r["actual"] is not None])
    if not overall["n"]:
        raise ValueError("all holdout targets are missing")
    summary = dict(folds=folds, step_hours=step, horizon_hours=horizon,
                   missing_targets=len(rows)-overall["n"], overall=overall,
                   by_origin=by_origin, by_lead={k:scores(by_lead[k]) for k in range(1,horizon+1)})
    return rows, summary
