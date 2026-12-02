"""V0 feasibility: a fixed 48-hour recursive forecast using Q1 2011."""
import csv
import gzip
import json
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np


def run():
    with gzip.open(Path(__file__).parent / "data/hourly.csv.gz", "rt") as f:
        obs = {datetime.fromisoformat(r["timestamp"]):int(r["count"]) for r in csv.DictReader(f)}
    hour = timedelta(hours=1)
    first, last = min(obs), max(obs)
    missing = int((last-first)/hour)+1-len(obs)
    origin = datetime(2011,4,1)
    lags = (1, 24, 168)
    def row(t, history):
        angle = 2*np.pi*t.hour/24
        return [1, np.sin(angle), np.cos(angle)] + [history[t-k*hour] for k in lags]
    X, y = [], []
    for t in sorted(obs):
        if t >= origin:
            break
        if all(t-k*hour in obs for k in lags):
            X.append(row(t,obs))
            y.append(obs[t])
    X = np.array(X)
    coefs = np.linalg.solve(X.T @ X + np.eye(X.shape[1]), X.T @ y)
    hist = {t:v for t,v in obs.items() if t < origin}
    errors, naive = [], []
    for i in range(48):
        t = origin+i*hour
        # Gap in the preceding week can stop this intentionally strict V0 probe.
        hist[t] = max(0,float(np.dot(row(t,hist),coefs)))
        if t in obs:
            errors.append(abs(obs[t]-hist[t]))
            naive.append(abs(obs[t]-hist[t-168*hour]))
    return dict(observations=len(obs), grid_missing=missing, fit_rows=len(y),
                first_prediction=origin.isoformat(), scored=len(errors),
                recursive_mae=float(np.mean(errors)), weekly_mae=float(np.mean(naive)))

if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
