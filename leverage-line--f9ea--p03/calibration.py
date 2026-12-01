"""Reproducible paired comparison of three small-sample line estimators."""
import argparse
import csv
import errno
import io
from dataclasses import asdict, dataclass
from itertools import combinations
import json
import math
from pathlib import Path
import random
from statistics import fmean, median
from tempfile import TemporaryDirectory

N = 41
LEVELS = (8, 14, 22)
CASES = [("clean", 0)] + [(condition, k) for k in LEVELS for condition in ("vertical", "good", "bad")]
METHODS = ("OLS", "Theil-Sen", "Siegel")


@dataclass(frozen=True)
class Line:
    intercept: float
    slope: float

    def at(self, x):
        return self.intercept + self.slope * x

    def rmse(self):
        return math.hypot(self.intercept - 0.5, (self.slope - 1.5) / math.sqrt(3))


@dataclass(frozen=True)
class Point:
    x: float
    y: float
    moved_or_shifted: bool


@dataclass(frozen=True)
class Design:
    noise: list
    remote_x: list
    order: list

    @classmethod
    def generate(cls, seed):
        rng = random.Random(seed)
        noise = [rng.gauss(0.0, 0.12) for _ in range(N)]
        remote_x = [rng.uniform(8.0, 10.0) for _ in range(N)]
        order = list(range(N))
        rng.shuffle(order)
        return cls(noise, remote_x, order)

    def sample(self, condition, k):
        if (condition, k) not in CASES:
            raise ValueError(f"unregistered sample ({condition}, {k})")
        selected = set(self.order[:k])
        points = []
        for i, (noise, far) in enumerate(zip(self.noise, self.remote_x)):
            changed = i in selected
            x = far if changed and condition in ("good", "bad") else -1 + 2 * i / (N - 1)
            shift = -4 * far if changed and condition in ("bad", "vertical") else 0
            points.append(Point(x, 0.5 + 1.5 * x + noise + shift, changed))
        return points


def fits(points):
    if len(points) < 2 or not all(math.isfinite(p.x) and math.isfinite(p.y) for p in points):
        raise ValueError("need at least two finite points")
    mx, my = fmean(p.x for p in points), fmean(p.y for p in points)
    sxx = math.fsum((p.x - mx) ** 2 for p in points)
    if not sxx or all(p.x == points[0].x for p in points):
        raise ValueError("need at least two distinct x coordinates")
    ols = math.fsum((p.x - mx) * (p.y - my) for p in points) / sxx
    incident = [[] for _ in points]
    all_slopes = []
    for (i, p), (j, q) in combinations(enumerate(points), 2):
        if p.x == q.x:
            continue
        slope = (q.y - p.y) / (q.x - p.x)
        all_slopes.append(slope)
        incident[i].append(slope)
        incident[j].append(slope)

    def joint_line(slope):
        return Line(median(p.y - slope * p.x for p in points), slope)

    return {
        "OLS": Line(my - ols * mx, ols),
        "Theil-Sen": joint_line(median(all_slopes)),
        "Siegel": joint_line(median(median(row) for row in incident)),
    }


def metric_row(seed, case, method, line):
    condition, k = case
    return dict(seed=seed, condition=condition, k=k, method=method,
                intercept=line.intercept, slope=line.slope,
                rmse=line.rmse(), slope_error=abs(line.slope - 1.5))


def summarize(rows):
    groups = {}
    for row in rows:
        groups.setdefault((row["condition"], row["k"], row["method"]), {})[row["seed"]] = row
    cells = []
    comparisons = []
    for cond, k in CASES:
        for method in METHODS:
            values = groups[cond, k, method].values()
            cells.append(dict(condition=cond, k=k, method=method,
                              median_rmse=median(row["rmse"] for row in values),
                              median_slope_error=median(row["slope_error"] for row in values)))
        for baseline, candidate in combinations(METHODS, 2):
            a, b = groups[cond, k, baseline], groups[cond, k, candidate]
            for metric in ("rmse", "slope_error"):
                delta = [a[seed][metric] - b[seed][metric] for seed in sorted(a)]
                comparisons.append(dict(condition=cond, k=k, baseline=baseline, candidate=candidate,
                                        metric=metric, wins=sum(d > 0 for d in delta),
                                        losses=sum(d < 0 for d in delta), ties=delta.count(0),
                                        median_improvement=median(delta)))

    def comparison(cond, k, baseline, candidate):
        return next(item for item in comparisons
                    if (item["condition"], item["k"], item["baseline"], item["candidate"], item["metric"])
                    == (cond, k, baseline, candidate, "rmse"))

    h1 = [comparison(cond, 8, "OLS", "Theil-Sen")["wins"] for cond in ("vertical", "bad")]
    h2 = comparison("bad", 14, "Theil-Sen", "Siegel")
    h3 = {cond: median(r["slope_error"] for r in groups[cond, k, "OLS"].values())
          for cond, k in (("clean", 0), ("good", 8))}
    return dict(seeds=[0, 99], cells=cells, paired=comparisons, hypotheses={
        "H1": dict(supported=min(h1) >= 80, vertical_wins=h1[0], bad_wins=h1[1]),
        "H2": dict(supported=h2["wins"] >= 80 and h2["median_improvement"] >= 0.5,
                   wins=h2["wins"], median_improvement=h2["median_improvement"]),
        "H3": dict(supported=h3["good"] < h3["clean"], median_slope_errors=h3)})


def to_json(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def publish_results(out, rows, summary):
    """Publish CSV and JSON together by renaming a fully written sibling directory."""
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    payloads = {"trials.csv": buf.getvalue().encode("utf-8"), "summary.json": to_json(summary).encode("utf-8")}

    def already_published():
        if out.is_symlink() or (out.exists() and not out.is_dir()):
            raise ValueError(f"{out}: choose an ordinary output directory")
        if not out.exists() or not any(out.iterdir()):
            return False
        for name, content in payloads.items():
            file = out / name
            if file.is_symlink() or not file.is_file() or file.read_bytes() != content:
                raise ValueError(f"{out}: contains different or incomplete results; choose a fresh directory")
        return True

    if already_published():
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".calibration-", dir=out.parent) as tmp:
        stage = Path(tmp) / "snapshot"
        stage.mkdir()
        for name, content in payloads.items():
            (stage / name).write_bytes(content)
        try:
            stage.replace(out)
        except OSError as exc:
            # Another writer can finish the same deterministic snapshot first.
            if exc.errno not in (errno.ENOTEMPTY, errno.EEXIST) or not already_published():
                raise


def experiment(out):
    rows = []
    for seed in range(100):
        design = Design.generate(seed)
        for case in CASES:
            lines = fits(design.sample(*case))
            rows.extend(metric_row(seed, case, name, line) for name, line in lines.items())
    summary = summarize(rows)
    publish_results(out, rows, summary)
    return summary["hypotheses"]


def replay(seed, condition, k):
    points = Design.generate(seed).sample(condition, k)
    lines = fits(points)
    return dict(seed=seed, condition=condition, k=k,
                fits={name: metric_row(seed, (condition, k), name, line) for name, line in lines.items()},
                points=[dict(i=i, **asdict(p), truth_residual=p.y - (0.5 + 1.5 * p.x),
                             fit_residual={name: p.y - line.at(p.x) for name, line in lines.items()})
                        for i, p in enumerate(points)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("run", help="write all 3,000 fit records and their paired summary")
    run.add_argument("--out", required=True, type=Path)
    single = sub.add_parser("replay", help="emit a single 41-point sample with fits and residuals")
    single.add_argument("--seed", type=int, required=True)
    single.add_argument("--condition", choices=["clean", "good", "bad", "vertical"], required=True)
    single.add_argument("--k", type=int, required=True)
    args = parser.parse_args()
    if args.action == "run":
        try:
            print(to_json(experiment(args.out)), end="")
        except (OSError, ValueError) as exc:
            parser.exit(1, f"Could not publish experiment: {exc}\n")
    else:
        if (args.condition, args.k) not in CASES:
            parser.error("choose clean with k=0, or vertical/good/bad with k=8,14,22")
        print(to_json(replay(args.seed, args.condition, args.k)), end="")


if __name__ == "__main__":
    main()
