"""Reproducible paired estimator experiment, standard library only."""
import argparse
import csv
import gzip
import io
import math
from pathlib import Path
import re
import statistics as st
import tempfile

from model import Camera, crossing, estimates, information_bounds, simulate, theory


CAMERA_FIELDS = ("diffusion", "interval", "exposure", "sigma", "frames")
PLAN_FIELDS = ("case", *CAMERA_FIELDS, "replicates", "seed")
RAW_FIELDS = ("case", "track", "seed", "step2", "lag1", "one", "cve")


def parse_case(row):
    label = row["case"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", label):
        raise ValueError("case must be a short ASCII letter/digit/hyphen/underscore label")
    cam = Camera(*(float(row[k]) for k in CAMERA_FIELDS[:-1]), int(row["frames"]))
    rep, seed = int(row["replicates"]), int(row["seed"])
    if not 2 <= rep <= 1_000_000 or rep * cam.frames > 10_000_000:
        raise ValueError("require 2..1000000 tracks and at most ten million frames per case")
    return label, cam, rep, seed


def load_plan(path):
    with path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != list(PLAN_FIELDS):
            raise ValueError("plan header must equal " + ",".join(PLAN_FIELDS))
        cases = []
        for line, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"wrong field count on plan line {line}")
            try:
                cases.append(parse_case(row))
            except ValueError as error:
                raise ValueError(f"plan line {line}: {error}") from error
    if not cases or len({c[0] for c in cases}) != len(cases):
        raise ValueError("plan must contain unique case labels and at least one case")
    return cases


def run_case(label, cam, rep, seed, raw, demo):
    scores = []
    for i in range(rep):
        trace = list(simulate(cam, seed + i))
        row = estimates([r[3] for r in trace], cam.interval)
        raw.writerow((label, i, seed + i, *row))
        scores.append(row)
        if i == 0:
            demo.writerows((label, seed, j, *r) for j, r in enumerate(trace))
    step2, lag1, one, cve = zip(*scores)
    one_err = [s - cam.diffusion for s in one]
    cve_err = [s - cam.diffusion for s in cve]
    gaps = [a*a - b*b for a, b in zip(one_err, cve_err)]
    gap, se = st.fmean(gaps), st.stdev(gaps)/math.sqrt(rep)
    return dict(case=label, **vars(cam), replicates=rep, seed=seed,
                step2=st.fmean(step2), lag1=st.fmean(lag1),
                one_bias=st.fmean(one_err), cve_bias=st.fmean(cve_err),
                one_rmse=math.sqrt(st.fmean(x*x for x in one_err)),
                cve_rmse=math.sqrt(st.fmean(x*x for x in cve_err)),
                one_neg=sum(s < 0 for s in one)/rep, cve_neg=sum(s < 0 for s in cve)/rep,
                mse_gap=gap, paired_se=se, lo95=gap-1.96*se, hi95=gap+1.96*se,
                **theory(cam))


def write_results(cases, dest):
    def writerows(name, fields, rows):
        with (dest/name).open("w", newline="", encoding="utf-8") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(fields)
            out.writerows(rows)
    writerows("plan.csv", PLAN_FIELDS, ((name,*vars(cam).values(),rep,seed)
                                         for name,cam,rep,seed in cases))
    reports = []
    with (dest/"tracks.csv.gz").open("wb") as binary, \
         gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as packed, \
         io.TextIOWrapper(packed, newline="", encoding="utf-8") as text, \
         (dest/"example-tracks.csv").open("w", newline="", encoding="utf-8") as demo:
        raw, sample = (csv.writer(s, lineterminator="\n") for s in (text, demo))
        raw.writerow(RAW_FIELDS)
        sample.writerow(("case", "seed", "frame", "start_time", "start_position",
                         "exposure_mean", "observation"))
        for case in cases:
            reports.append(run_case(*case, raw, sample))
    writerows("summary.csv", reports[0].keys(), (r.values() for r in reports))
    lengths = sorted({c[1].frames for c in cases})
    writerows("crossings.csv", ("frames","increments","r_lower","r_upper"),
              ((frames, frames-1, *crossing(frames)) for frames in lengths))
    precision = []
    for (_, cam, _, _), r in zip(cases, reports):
        fixed, joint = information_bounds(cam)
        observed = ("one" if r["hi95"] < 0 else "cve" if r["lo95"] > 0
                    else "unresolved")
        risk = r["mse_gap_exact"]
        exact = "one" if risk < 0 else "cve" if risk > 0 else "tie"
        reduced = ((cam.sigma**2-cam.diffusion*cam.exposure/3)/(cam.diffusion*cam.interval)
                   if cam.diffusion else None)
        precision.append((r["case"], reduced, exact, observed, fixed, joint,
                          r["cve_rmse_exact"]/joint if joint else None))
    writerows("precision.csv", ("case","reduced_error","exact_lower_mse","mc_lower_mse_95",
              "cr_sd_known_sigma","cr_sd_unknown_sigma","cve_sd_over_joint_bound"),precision)
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    study = sub.add_parser("study", help="run the rows of a CSV plan")
    study.add_argument("--plan", required=True, type=Path)
    run = sub.add_parser("run", help="run one camera configuration")
    for arg, kind, default in (("diffusion",float,1), ("interval",float,1),
                              ("exposure",float,.75), ("sigma",float,.5),
                              ("frames",int,9), ("replicates",int,1024), ("seed",int,1234)):
        run.add_argument("--"+arg, type=kind, default=default)
    for command in (run, study):
        command.add_argument("--out", required=True, type=Path, help="new output directory")
    args = parser.parse_args()
    try:
        cases = (load_plan(args.plan) if args.command == "study" else
                 [parse_case(dict(case="custom", **vars(args)))])
        if args.out.exists():
            raise ValueError(f"output already exists: {args.out}")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as scratch:
            staged = Path(scratch)/"results"
            staged.mkdir()
            reports = write_results(cases, staged)
            staged.rename(args.out)
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"error: {error}\n")
    print("case             RMSE(one) RMSE(CVE)    paired MSE difference [approx. 95% CI]")
    for r in reports:
        print(f"{r['case']:16} {r['one_rmse']:9.4g} {r['cve_rmse']:9.4g}    "
              f"{r['mse_gap']:+.4g} [{r['lo95']:+.4g}, {r['hi95']:+.4g}]")
    print(f"Saved {len(reports)} case(s) to {args.out}")


if __name__ == "__main__":
    main()
