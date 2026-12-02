"""Reproduce the frozen policy on the official PSPLIB single-mode J30 suite."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import statistics
from zipfile import ZipFile

from model import Project
from schedule import audit, schedule

ROOT = Path(__file__).resolve().parent
HASHES = ("acd65524b95108a7ba08c1e512ffc6d028e9ba86a2a898b4462f71953e0f8467",
          "9036456d909d5d2102975c13dd6fe36fe503b3ed1df5b91fa652aa7dc9648ee3")


def numeric_rows(section):
    return [[int(word) for word in line.split()] for line in section.splitlines()
            if re.fullmatch(r"\s*\d+(?:\s+\d+)*\s*", line)]


def read_project(text):
    prec, rest = text.split("PRECEDENCE RELATIONS:", 1)[1].split("REQUESTS/DURATIONS:", 1)
    req, capacities = rest.split("RESOURCEAVAILABILITIES:", 1)
    successors = {}
    for job, modes, n, *children in numeric_rows(prec):
        if modes != 1 or n != len(children):
            raise ValueError("invalid single-mode precedence")
        successors[job] = children
    demands = {job: (duration, units) for job, mode, duration, *units in numeric_rows(req) if mode == 1}
    capacity, = numeric_rows(capacities)
    if set(successors) != set(range(1, 33)) or set(demands) != set(successors) or len(capacity) != 4:
        raise ValueError("expected the 32-node, four-resource J30 layout")
    if any(demands[j] != (0, [0]*4) for j in (1, 32)) or successors[32]:
        raise ValueError("invalid source/sink")
    resources = [f"R{i+1}" for i in range(4)]
    tasks = []
    for job in range(2, 32):
        duration, units = demands[job]
        parents = [f"{j:02d}" for j, children in successors.items() if j != 1 and job in children]
        tasks.append(dict(id=f"{job:02d}", duration=duration, demand=dict(zip(resources, units, strict=True)), after=parents))
    return Project.read(dict(capacity=dict(zip(resources, capacity)), tasks=tasks))


def run(archive, optimum, output):
    for path, expected in zip((archive, optimum), HASHES):
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"{path}: source revision differs from archived study")
    opt = {}
    for line in optimum.read_text(encoding="latin1").splitlines():
        fields = line.split()
        if len(fields) == 4 and all(s.isdecimal() for s in fields[:3]):
            group, instance, makespan = map(int, fields[:3])
            opt[f"j30{group}_{instance}.sm"] = makespan
    lock = json.loads((ROOT/"results/lock.json").read_text())
    fixed, threshold = lock["fixed"], lock["threshold"]
    rows = []
    with ZipFile(archive) as z:
        if len(z.namelist()) != 480 or set(z.namelist()) != set(opt):
            raise ValueError("instance names diverge from the 480 proven optima")
        for name in sorted(opt):
            project = read_project(z.read(name).decode("ascii"))
            row = dict(instance=name, optimum=opt[name], bound=project.bound)
            for rule, label in [(fixed,"fixed"),("switch","switch")]:
                row[label] = audit(project, schedule(project,rule,threshold))
                row[label+"_best4"] = min(audit(project,schedule(project,rule,threshold,k)) for k in range(4))
            if project.bound > opt[name] or min(row[x] for x in ("fixed","switch","fixed_best4","switch_best4")) < opt[name]:
                raise ValueError(f"{name}: schedule or lower bound disagrees with certified optimum")
            rows.append(row)
    with output.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for method in ("fixed","switch","fixed_best4","switch_best4"):
        count = sum(r[method]==r["optimum"] for r in rows)
        gap = statistics.fmean(100*(r[method]/r["optimum"]-1) for r in rows)
        print(f"{method}: {count}/480 optimal, mean gap {gap:.4f}%")
    for label in ("","_best4"):
        gains = [100*(1-r["switch"+label]/r["fixed"+label]) for r in rows]
        print(f"switch vs fixed{label}: {statistics.fmean(gains):.4f}% gain, "
              f"{sum(g>0 for g in gains)} wins, {sum(g==0 for g in gains)} ties, {sum(g<0 for g in gains)} losses")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=Path)
    ap.add_argument("optimum", type=Path)
    ap.add_argument("new_csv", type=Path)
    args = ap.parse_args()
    try:
        run(args.archive, args.optimum, args.new_csv)
    except (OSError, ValueError) as exc:
        ap.exit(2, f"J30: {exc}\n")
