"""Fit and audit a regularized independent-Poisson football model."""
import argparse
import csv
from datetime import date
import hashlib
from itertools import groupby
import json
import math
import os
from pathlib import Path
import sys
import tempfile

import numpy as np
from scipy.optimize import minimize
from scipy.special import i0e, ive
from scipy.stats import poisson, skellam

FIELDS = "date season home away home_goals away_goals".split()
SIDES = ("home", "away")
METRICS = ("score_nll", "result_nll", "brier")


def digest(obj):
    encoded = json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                         separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def check_date(value):
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError("日期请使用 YYYY-MM-DD")
    return value


def check_goals(value):
    s = str(value)
    if not s.isascii() or not s.isdecimal() or len(s) > 2:
        raise ValueError("比分必须是 0–99 的整数")
    return int(s)


def check_teams(home, away):
    if not home.strip() or not away.strip() or home == away:
        raise ValueError("主客队需要两个不同的非空名称")


def load_matches(path):
    matches, seen = [], set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("CSV 表头应为 " + ",".join(FIELDS))
        for line, row in enumerate(reader, 2):
            try:
                if None in row or None in row.values():
                    raise ValueError("列数不匹配")
                row = {k: v.strip() for k, v in row.items()}
                check_date(row["date"])
                check_teams(row["home"], row["away"])
                key = (row["date"], row["home"], row["away"])
                if key in seen:
                    raise ValueError("日期与主客队重复")
                if not row["season"]:
                    raise ValueError("赛季不能为空")
                seen.add(key)
                for side in SIDES:
                    name = side + "_goals"
                    row[name] = check_goals(row[name])
            except ValueError as error:
                raise ValueError(f"CSV 第 {line} 行：{error}") from error
            matches.append(row)
    return sorted(matches, key=lambda r: (r["date"], r["home"], r["away"]))


def fit(train, cutoff, penalty):
    names = sorted({r[s] for r in train for s in SIDES})
    index = {team: i for i, team in enumerate(names)}
    n = len(names)
    scorer = np.array([index[r[s]] for r in train for s in SIDES])
    opponent = scorer.reshape(-1, 2)[:, ::-1].flatten()
    home = np.tile([1, 0], len(train))
    goals = np.array([r[s + "_goals"] for r in train for s in SIDES])
    # Each role gets one pseudo-observation with one goal and zero team effects.
    role_mean = (goals.reshape(-1, 2).sum(axis=0) + 1) / (len(train) + 1)

    def objective(theta):
        intercept, advantage = theta[:2]
        attack, concede = theta[2:2+n], theta[2+n:]
        eta = intercept + advantage * home + attack[scorer] + concede[opponent]
        mu = np.exp(eta)
        role_eta = np.array([intercept + advantage, intercept])
        pseudo_mu = np.exp(role_eta)
        loss = sum(mu - goals * eta) + sum(pseudo_mu - role_eta)
        loss += penalty * np.dot(theta[2:], theta[2:]) / 2
        residual = mu - goals
        grad = np.r_[residual.sum() + pseudo_mu.sum() - 2,
                     residual[::2].sum() + pseudo_mu[0] - 1,
                     np.bincount(scorer, residual, minlength=n) + penalty * attack,
                     np.bincount(opponent, residual, minlength=n) + penalty * concede]
        return loss, grad

    initial = np.r_[math.log(role_mean[1]), math.log(role_mean[0]/role_mean[1]), np.zeros(2*n)]
    result = minimize(objective, initial, jac=True, method="L-BFGS-B",
                      options={"ftol": 1e-13, "gtol": 1e-7, "maxiter": 2000})
    if not result.success:
        raise ValueError("训练未收敛：" + result.message)
    theta = result.x.tolist()
    model = dict(schema="scoreline.model.v1", cutoff=cutoff, train_n=len(train),
                 training_sha256=digest(train), last_training_date=train[-1]["date"],
                 penalty=penalty, intercept=theta[0], home_advantage=theta[1],
                 baseline_rates=role_mean.tolist(),
                 teams={name: dict(attack=theta[2+i], concede=theta[2+n+i]) for i, name in enumerate(names)},
                 fit_iterations=result.nit, max_abs_gradient=float(np.max(np.abs(result.jac))))
    return {**model, "model_id": digest(model)}


def check_artifact(obj, key, schema):
    if not isinstance(obj, dict) or obj.get("schema") != schema:
        raise ValueError("未知制品类型")
    if obj.get(key) != digest({k:v for k,v in obj.items() if k != key}):
        raise ValueError("制品摘要不一致")


def rates(model, home, away):
    neutral = dict(attack=0, concede=0)
    h = model["teams"].get(home, neutral)
    a = model["teams"].get(away, neutral)
    return (math.exp(model["intercept"] + model["home_advantage"] + h["attack"] + a["concede"]),
            math.exp(model["intercept"] + a["attack"] + h["concede"]))


def outcomes(h, a):
    # Evaluate each win as a lower tail; 1 - CDF loses small but representable wins.
    direct = [float(skellam.cdf(-1, a, h)), float(skellam.pmf(0, h, a)), float(skellam.cdf(-1, h, a))]
    return [p if p > 0 else math.exp(log_outcome(h, a, i, 0.0)) for i,p in enumerate(direct)]


def log_outcome(h, a, outcome, probability):
    if probability >= sys.float_info.min:
        return math.log(probability)
    # A float probability can genuinely underflow. Factor exp(-(sqrt(h)-sqrt(a))²)
    # out of every Skellam mass, and sum the winning side in the scaled domain.
    z = 2 * math.sqrt(h) * math.sqrt(a)
    shift = -(math.sqrt(h) - math.sqrt(a))**2
    if outcome == 1:
        return shift + math.log(i0e(z))
    winner, loser = (h, a) if outcome == 0 else (a, h)
    log_ratio = (math.log(winner) - math.log(loser)) / 2
    if log_ratio >= 0:
        raise ValueError("胜负概率计算异常")
    total = -math.inf
    k = 1
    while True:
        bessel = ive(k, z)
        if bessel == 0:
            break
        term = math.log(bessel) + k * log_ratio
        total = float(np.logaddexp(total, term))
        # I_(k+1)(z) <= I_k(z), so the remaining tail admits a geometric bound.
        if term + log_ratio - math.log(-math.expm1(log_ratio)) < total - 37:
            break
        k += 1
    return shift + total


def score(hg, ag, rate_pair, probabilities):
    outcome = 0 if hg > ag else 1 if hg == ag else 2
    # logpmf keeps exact-score losses meaningful even outside the displayed grid.
    nll = -sum(poisson.logpmf([hg, ag], rate_pair))
    return dict(score_nll=float(nll), result_nll=-log_outcome(*rate_pair, outcome, probabilities[outcome]),
                brier=sum((p - (i == outcome))**2 for i, p in enumerate(probabilities)))


def score_row(model, row):
    hg, ag = row["home_goals"], row["away_goals"]
    result = {**row, "model_id": model["model_id"]}
    for side in SIDES:
        result["cold_" + side] = int(row[side] not in model["teams"])
    for prefix, pair in [("", rates(model, row["home"], row["away"])), ("base_", model["baseline_rates"])]:
        probs = outcomes(*pair)
        result.update({prefix + k:v for k,v in zip(("mu_home","mu_away","p_home","p_draw","p_away"), [*pair,*probs])})
        result.update({prefix+k:v for k,v in score(hg, ag, pair, probs).items()})
    return result


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf8")


def save_new(path, obj):
    # Link a completed sibling file into place; two writers cannot clobber each other.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
    try:
        write_json(tmp, obj)
        os.link(tmp, path)
    finally:
        tmp.unlink()


def load_split(args):
    cutoff = check_date(args.cutoff)
    if not math.isfinite(args.penalty) or args.penalty <= 0:
        raise ValueError("惩罚系数必须有限且大于零")
    data = load_matches(args.data)
    train = [r for r in data if r["date"] < cutoff]
    test = [r for r in data if r["date"] >= cutoff]
    if not train:
        raise ValueError("截止日前需要已完赛记录")
    return cutoff, data, train, test


def train_only(args):
    cutoff, _, train, _ = load_split(args)
    save_new(args.out, fit(train, cutoff, args.penalty))
    print(f"模型已保存，训练 {len(train)} 场")


def run(args):
    if args.out.exists():
        raise ValueError("输出目录已存在，请指定一个新目录")
    cutoff, data, train, test = load_split(args)
    if not test:
        raise ValueError("回测需要截止日或之后的已完赛记录；赛前建模请用 train")
    model = fit(train, cutoff, args.penalty)
    predictions = [score_row(model, r) for r in test]
    report = dict(cutoff=cutoff, train_n=len(train), test_n=len(test),
                  model_id=model["model_id"], dataset_sha256=digest(data),
                  test_first=test[0]["date"], test_last=test[-1]["date"],
                  cold_matches=sum(bool(r["cold_home"] or r["cold_away"]) for r in predictions))
    for prefix, label in [("", "team"), ("base_", "baseline")]:
        report[label] = {k:sum(r[prefix+k] for r in predictions)/len(test) for k in METRICS}
    report["team_minus_baseline_score_nll"] = report["team"]["score_nll"] - report["baseline"]["score_nll"]
    with tempfile.TemporaryDirectory(dir=args.out.parent) as folder:
        staged = Path(folder)/"run"
        staged.mkdir()
        write_json(staged/"model.json", model)
        write_json(staged/"report.json", report)
        with (staged/"predictions.csv").open("w", newline="", encoding="utf8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(predictions[0]))
            writer.writeheader()
            writer.writerows(predictions)
        staged.rename(args.out)
    print(json.dumps(report, ensure_ascii=False, indent=2))


def online(args):
    """Compare daily expanding-history fits with the two frozen forecasts."""
    if args.out.exists():
        raise ValueError("输出目录已存在，请指定一个新目录")
    cutoff, data, train, test = load_split(args)
    if not test:
        raise ValueError("逐日对照需要截止日或之后的已完赛记录")
    frozen = fit(train, cutoff, args.penalty)
    history = list(train)
    records = []
    for day, matches in groupby(test, key=lambda r: r["date"]):
        today = list(matches)
        daily = fit(history, day, args.penalty)
        for row in today:
            current = score_row(daily, row)
            static = score_row(frozen, row)
            current.update(train_n=len(history), last_training_date=daily["last_training_date"],
                           train_sha256=daily["training_sha256"],
                           initially_cold=int(bool(static["cold_home"] or static["cold_away"])))
            current.update({"fixed_" + k:v for k,v in static.items() if k not in row})
            records.append(current)
        history.extend(today)

    report = dict(cutoff=cutoff, dataset_sha256=digest(data), initial_train=len(train),
                  test_n=len(test), dates=len({r["date"] for r in test}),
                  currently_cold=sum(bool(r["cold_home"] or r["cold_away"]) for r in records))
    for group, rows in (("all", records), ("initial_cold", [r for r in records if r["initially_cold"]]),
                        ("initial_known", [r for r in records if not r["initially_cold"]])):
        result = {"n":len(rows)}
        if rows:
            for key,prefix in (("daily_team",""),("daily_baseline","base_"),
                               ("frozen_team","fixed_"),("frozen_baseline","fixed_base_")):
                result[key] = {m: math.fsum(r[prefix+m] for r in rows)/len(rows) for m in METRICS}
            result["daily_team_worse_score_nll_matches"] = sum(r["score_nll"] > r["fixed_score_nll"] for r in rows)
        report[group] = result
    with tempfile.TemporaryDirectory(dir=args.out.parent) as folder:
        staged = Path(folder)/"run"
        staged.mkdir()
        write_json(staged/"report.json", report)
        with (staged/"predictions.csv").open("w", newline="", encoding="utf8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
        staged.rename(args.out)
    print(json.dumps(report, ensure_ascii=False, indent=2))


def predict(args):
    model = json.loads(args.model.read_text(encoding="utf8"))
    check_artifact(model, "model_id", "scoreline.model.v1")
    home, away = args.home.strip(), args.away.strip()
    check_teams(home, away)
    if check_date(args.date) < model["cutoff"]:
        raise ValueError("预测日期必须位于训练截止日或之后")
    if not 0 <= args.grid <= 30:
        raise ValueError("比分表上限需在 0–30 之间")
    h, a = rates(model, home, away)
    ix = np.arange(args.grid+1)
    grid = np.outer(poisson.pmf(ix, h), poisson.pmf(ix, a))
    tail = poisson.sf(args.grid, h) + poisson.cdf(args.grid, h) * poisson.sf(args.grid, a)
    ticket = dict(schema="scoreline.fixture.v1", model_id=model["model_id"], cutoff=model["cutoff"],
                  date=args.date, home=home, away=away, cold=[s for s in (home,away) if s not in model["teams"]],
                  rates=[h,a], home_draw_away=outcomes(h,a), baseline_rates=model["baseline_rates"],
                  max_display_goals=args.grid, grid_home_rows_away_columns=grid.tolist(), outside_grid=float(tail))
    save_new(args.out, {**ticket, "fixture_id": digest(ticket)})
    print(f"{home} — {away} | 主/平/客 " + " / ".join(f"{v:.1%}" for v in ticket["home_draw_away"]))


def record(args):
    obj = json.loads(args.input.read_text(encoding="utf8"))
    previous = []
    if isinstance(obj, dict) and obj.get("schema") == "scoreline.receipt.v1":
        check_artifact(obj, "receipt_id", "scoreline.receipt.v1")
        previous = obj["revisions"]
        obj = obj["fixture"]
    check_artifact(obj, "fixture_id", "scoreline.fixture.v1")
    hg, ag = check_goals(args.home_goals), check_goals(args.away_goals)
    revision = dict(revision=len(previous)+1, home_goals=hg, away_goals=ag,
                    team=score(hg, ag, obj["rates"], obj["home_draw_away"]),
                    baseline=score(hg, ag, obj["baseline_rates"], outcomes(*obj["baseline_rates"])))
    receipt = dict(schema="scoreline.receipt.v1", fixture=obj, revisions=[*previous, revision])
    save_new(args.out, {**receipt, "receipt_id": digest(receipt)})
    print(json.dumps(revision, indent=2))


def main():
    parser = argparse.ArgumentParser(description="双泊松赛果台 · 离线训练与赛果复核")
    subs = parser.add_subparsers(required=True)
    cmd = subs.add_parser("run", help="按日期训练并导出整个留出集")
    live = subs.add_parser("train", help="仅用截止日前的赛果建模，供下一场预测")
    roll = subs.add_parser("online", help="按日扩展训练，与冻结模型逐场对照")
    roll.add_argument("--cutoff", default="2023-08-01")
    roll.set_defaults(work=online)
    for fit_cmd in (cmd,live,roll):
        fit_cmd.add_argument("--data", required=True, type=Path)
        fit_cmd.add_argument("--penalty", default=8., type=float)
    live.add_argument("--cutoff", required=True)
    live.set_defaults(work=train_only)
    cmd.add_argument("--cutoff", default="2023-08-01")
    cmd.set_defaults(work=run)
    pred = subs.add_parser("predict", help="生成赛前比分表和冻结的预测单")
    pred.add_argument("--model", required=True, type=Path)
    for arg in ("date","home","away"):
        pred.add_argument("--"+arg, required=True)
    pred.add_argument("--grid", default=6, type=int)
    pred.set_defaults(work=predict)
    rec = subs.add_parser("record", help="回填或更正，保留原预测与修订历史")
    rec.add_argument("--input", type=Path, required=True)
    for arg in ("home-goals","away-goals"):
        rec.add_argument("--"+arg, required=True)
    rec.set_defaults(work=record)
    for sub in (cmd,live,roll,pred,rec):
        sub.add_argument("--out", type=Path, required=True, help="尚未存在的输出路径，父目录须存在")
    args = parser.parse_args()
    try:
        args.work(args)
    except (ValueError, OverflowError, OSError, csv.Error, KeyError) as error:
        print(f"错误：{error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
