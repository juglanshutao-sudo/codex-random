"""Ridge autoregression on clock-aligned counts and calendar harmonics."""
from dataclasses import dataclass
from datetime import datetime
import json
import os
from tempfile import NamedTemporaryFile
from pathlib import Path
import numpy as np
from series import HOUR, parse_hour

LAGS = (1, 2, 24, 48, 167, 168, 169, 336)
WARMUP = max(LAGS)
RIDGE = 12.0
EPOCH = datetime(2000,1,3)  # Monday midnight on the input clock
SCHEMA = "cycle-cast.ridge.v1"


def calendar(hours):
    hours = np.asarray(hours)
    day = np.floor_divide(hours, 24)
    tod = 2 * np.pi * (hours % 24) / 24
    weekend = (day % 7 >= 5).astype(float)
    annual = 2 * np.pi * day / 365.2425
    weekly = 2 * np.pi * (day % 7) / 7
    columns = [weekend, np.sin(weekly), np.cos(weekly), np.sin(annual), np.cos(annual)]
    for k in range(1, 7):
        for wave in (np.sin(k*tod), np.cos(k*tod)):
            columns.extend([wave, wave*weekend])
    return np.column_stack(columns)


N_FEATURES = 29 + len(LAGS)


def fill_history(raw):
    """At a gap, prefer the prior week's clock hour, then yesterday, then last hour."""
    history = np.array(raw, dtype=float, copy=True)
    for t in np.flatnonzero(np.isnan(raw)):
        for lag in (168, 24, 1):
            if t >= lag:
                history[t] = history[t-lag]
                break
    return history


@dataclass
class Model:
    last: datetime
    intercept: float
    weights: np.ndarray
    history: np.ndarray
    fit_rows: int

    def save(self, path):
        data = dict(schema=SCHEMA, last=self.last.isoformat(), intercept=self.intercept,
                    weights=self.weights.tolist(), history=self.history.tolist(),
                    fit_rows=self.fit_rows)
        payload = json.dumps(data, indent=2, allow_nan=False)+"\n"
        target = Path(path)
        temp = NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False)
        try:
            with temp:
                temp.write(payload)
            os.replace(temp.name, target)
        finally:
            Path(temp.name).unlink(missing_ok=True)

    @classmethod
    def load(cls, path):
        obj = json.loads(Path(path).read_text())
        try:
            if not isinstance(obj, dict):
                raise ValueError("model JSON must contain an object")
            if type(obj.get("fit_rows")) is not int:
                raise ValueError("model fit_rows must be an integer")
            if obj["schema"] != SCHEMA:
                raise ValueError("unknown model schema")
            model = cls(parse_hour(obj["last"]), float(obj["intercept"]),
                        np.asarray(obj["weights"], dtype=float), np.asarray(obj["history"], dtype=float),
                        int(obj["fit_rows"]))
            if (model.weights.shape != (N_FEATURES,) or model.history.shape != (WARMUP,)
                    or not np.isfinite(model.weights).all() or not np.isfinite(model.history).all()
                    or not np.isfinite(model.intercept) or np.any(model.history < 0) or model.fit_rows < 24):
                raise ValueError("invalid model dimensions or parameters")
            return model
        except (KeyError, TypeError, OverflowError) as e:
            raise ValueError(f"invalid model file: {e}") from None


def fit(start, raw):
    known = np.flatnonzero(~np.isnan(raw))
    rows = known[known >= WARMUP]
    if len(rows) < 24:
        raise ValueError(f"need 24 observed targets after the {WARMUP}-hour lag warmup")
    hist = fill_history(raw)
    hours = (start-EPOCH)//HOUR + rows
    lagged = np.column_stack([hist[rows-k] for k in LAGS])
    x = np.column_stack((calendar(hours), lagged))
    y = raw[rows]
    mean = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale < 1e-10] = 1
    x = (x-mean)/scale
    # Intercept is unpenalized. Resolve ridge in standardized coordinates,
    # then store coefficients in original units for self-contained inference.
    weights = np.linalg.solve(x.T@x + RIDGE*np.eye(x.shape[1]), x.T@(y-y.mean())) / scale
    return Model(start + (len(raw)-1)*HOUR, float(y.mean()-mean@weights),
                 weights, hist[-WARMUP:].copy(), len(rows))


def forecast(model, steps):
    if steps < 1:
        raise ValueError("horizon must be positive")
    hist = list(model.history)
    baseline = list(model.history)
    first = (model.last-EPOCH)//HOUR + 1
    clock = calendar(np.arange(first, first+steps))
    result = []
    for k, cal in enumerate(clock, 1):
        x = np.concatenate((cal,[hist[-lag] for lag in LAGS]))
        value = float(model.intercept+x@model.weights)
        if not np.isfinite(value):
            raise ValueError("forecast exceeded the numerical range")
        hist.append(max(0.0, value))
        baseline.append(baseline[-168])
        result.append(dict(timestamp=(model.last + k*HOUR).isoformat(timespec="minutes"),
                           lead=k, forecast=hist[-1], weekly=baseline[-1]))
    return result
