"""Compare short-window direct-path delay estimators on paired observations."""
import argparse
import csv
import itertools
import json
from pathlib import Path

import numpy as np

RATE = 16000
SAMPLES = 160
LIMIT = 20
ROOT_SEED = 20261201
METHODS = ("raw", "phat")
CONDITIONS = tuple(itertools.product(("wide", "ar95"), (-6, 0, 8), (0.0, 0.8, 1.3)))


def scores(ref, obs, limit):
    ref, obs = (np.asarray(s, dtype=float) for s in (ref, obs))
    if ref.ndim != 1 or ref.shape != obs.shape or not 0 <= limit < ref.size:
        raise ValueError("需要等长一维通道，搜索上限必须在 0 至窗长减一之间")
    if not np.isfinite(ref).all() or not np.isfinite(obs).all():
        raise ValueError("观测须为有限数字")
    if np.all(ref == ref[0]) or np.all(obs == obs[0]):
        raise ValueError("恒定或无声通道无法估计时差")
    # Positive powers of two preserve peak order. Rescale extreme channels
    # before centering so neither the mean nor the FFT product over/underflows.
    def center(channel):
        exponent = int(np.frexp(np.max(np.abs(channel)))[1])
        if abs(exponent) > 200:
            channel = np.ldexp(channel, -exponent)
        return channel - channel.mean()

    ref, obs = center(ref), center(obs)
    size = 1 << (2 * len(ref) - 2).bit_length()
    cross = np.fft.rfft(obs, size) * np.conj(np.fft.rfft(ref, size))
    mag = abs(cross)
    if mag.max() == 0:
        raise ValueError("观测无共同频率能量")
    lags = np.arange(-limit, limit + 1)
    raw = np.fft.irfft(cross, size)[lags]
    phat = np.fft.irfft(cross / np.maximum(mag, mag.max() * 1e-12), size)[lags]
    return lags, (raw, phat)


def estimate(ref, obs, limit=LIMIT):
    lags, curves = scores(ref, obs, limit)
    return {method: int(lags[np.argmax(curve)]) for method, curve in zip(METHODS, curves)}


def synth(shape, snr, gain, seed):
    rng = np.random.default_rng(seed)
    delay, extra = int(rng.integers(-9, 10)), int(rng.integers(4, 11))
    source = rng.standard_normal(SAMPLES + 256)
    if shape == "ar95":
        for i in range(1, len(source)):
            source[i] += 0.95 * source[i - 1]
    at = 128 + np.arange(SAMPLES)
    direct = source[at]
    sigma = np.std(direct) * 10 ** (-snr / 20)
    ref = direct + sigma * rng.standard_normal(SAMPLES)
    obs = source[at - delay] + gain * source[at - delay - extra]
    obs += sigma * rng.standard_normal(SAMPLES)
    return ref, obs, delay, delay + extra


def write_csv(path, rows):
    rows = list(rows)
    with path.open("w", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_pair(path):
    with path.open(newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or not {"ref", "obs"} <= set(reader.fieldnames):
            raise ValueError("CSV 需要 ref 和 obs 两列")
        pairs = [(float(row["ref"]), float(row["obs"])) for row in reader]
    if not pairs:
        raise ValueError("CSV 没有样本")
    return np.asarray(pairs).T


def summarize(rows, cell):
    shape, snr, gain = CONDITIONS[cell]
    truth = np.array([r["truth"] for r in rows])
    result = dict(shape=shape, snr_db=snr, gain=gain, n=len(rows))
    hits = []
    for method in METHODS:
        prediction = np.array([r[method] for r in rows])
        err = abs(prediction - truth)
        hits.append((err <= 1).astype(int))
        result[method + "_hit"] = float(np.mean(err <= 1))
        result[method + "_mae"] = float(np.mean(err))
        if gain:
            echoes = np.array([r["echo"] for r in rows])
            result[method + "_echo"] = float(np.mean(abs(prediction - echoes) <= 1))
        else:
            result[method + "_echo"] = None
    delta = hits[1] - hits[0]
    rng = np.random.default_rng(np.random.SeedSequence([ROOT_SEED, 999, cell]))
    samples = np.concatenate([rng.choice(delta, (100, len(rows))).mean(axis=1) for _ in range(40)])
    result.update(delta=float(delta.mean()), ci_lo=float(np.quantile(samples, .025)),
                  ci_hi=float(np.quantile(samples, .975)))
    return result


def benchmark(out, per_cell):
    if not 1 <= per_cell <= 10000:
        raise ValueError("每格试验数需在 1 至 10000 之间")
    out.mkdir(parents=True, exist_ok=True)
    records, summaries = [], []
    for cell, (shape, snr, gain) in enumerate(CONDITIONS):
        rows = []
        for trial in range(per_cell):
            seed = ROOT_SEED * 1000000 + cell * 10000 + trial
            ref, obs, truth, echo = synth(shape, snr, gain, seed)
            pred = estimate(ref, obs)
            rows.append(dict(cell=cell, trial=trial, seed=seed, shape=shape, snr_db=snr,
                             gain=gain, truth=truth, echo=echo if gain else "", **pred))
        summaries.append(summarize(rows, cell))
        records.extend(rows)
    write_csv(out / "trials.csv", records)
    write_csv(out / "conditions.csv", summaries)
    primary = next(s for s in summaries if (s["shape"], s["snr_db"], s["gain"]) == ("ar95", 8, .8))
    print(json.dumps(dict(paired_trials=len(records), primary=primary,
                          threshold_met=primary["delta"] >= .05), ensure_ascii=False, indent=2))


def replay(cell, trial, out):
    if not 0 <= cell < len(CONDITIONS) or not 0 <= trial < 10000:
        raise ValueError("格号应为 0–17，样本号应为 0–9999")
    shape, snr, gain = CONDITIONS[cell]
    ref, obs, truth, echo = synth(shape, snr, gain, ROOT_SEED * 1000000 + cell * 10000 + trial)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "pair.csv", (dict(ref=r, obs=o) for r, o in zip(ref, obs)))
    lags, (raw, phat) = scores(ref, obs, LIMIT)
    write_csv(out / "peaks.csv", (dict(lag=int(l), raw=r, phat=p) for l, r, p in zip(lags, raw, phat)))
    print(json.dumps(dict(cell=cell, trial=trial, shape=shape, snr_db=snr, gain=gain, truth=truth,
                          echo=echo if gain else None, **estimate(ref, obs)), indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("benchmark", help="重跑所有条件，写逐试验及分层 CSV")
    run.add_argument("--out", type=Path, required=True)
    run.add_argument("--per-cell", type=int, default=128)
    demo = sub.add_parser("replay", help="从格号与样本号还原双通道与相关峰")
    demo.add_argument("cell", type=int)
    demo.add_argument("trial", type=int)
    demo.add_argument("--out", type=Path, required=True)
    read = sub.add_parser("estimate", help="测量 ref,obs 两列的同采样率 CSV")
    read.add_argument("csv", type=Path)
    read.add_argument("--rate", type=float, default=RATE)
    read.add_argument("--max-lag", type=int, default=LIMIT)
    args = parser.parse_args()
    try:
        if args.action == "benchmark":
            benchmark(args.out, args.per_cell)
        elif args.action == "replay":
            replay(args.cell, args.trial, args.out)
        else:
            if not np.isfinite(args.rate) or args.rate <= 0:
                raise ValueError("采样率必须为正有限数")
            delays = estimate(*read_pair(args.csv), args.max_lag)
            print(json.dumps({m: dict(samples=d, ms=1000 * d / args.rate) for m, d in delays.items()}, indent=2))
    except (ValueError, TypeError, OSError) as exc:
        parser.exit(2, f"输入或文件错误：{exc}\n")


if __name__ == "__main__":
    main()
