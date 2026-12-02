"""Reproduce the seeded oracle comparison, priority-first baseline and scaling rows."""
import argparse
import csv
import math
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit import check_optimum, verify
from model import parse, duration, leg_matrix, slot
from optimizer import solve, CapacityError


def corpus(seed):
    rng = random.Random(seed)
    n = 3 + seed % 5
    points = [(359,0), (0,0), (1,0), (3,2), (359,4), (4,6), (0,89.6), (185,89.9)]
    if seed % 4 == 1:
        points = [(ra, 87 + dec/35) for ra, dec in points]
    seconds = rng.randint(26, 80)
    def point():
        x,y = rng.choice(points)
        return dict(ra_deg=x, dec_deg=y)
    targets = []
    for i in range(n):
        windows = []
        for _ in range(rng.choices([0,1,2,3], weights=[1,3,4,4])[0]):
            a = rng.randint(0, seconds-3)
            windows.append([a, rng.randint(a+1, seconds)])
        targets.append(dict(id=f"T{i}", pointing=point(), exposure_s=rng.randint(2,9),
                            priority=rng.randint(1,9), windows=windows))
    return parse(dict(night_s=seconds, start=point(), slew_rate_arcsec_s=rng.choice([1200,3600,15000]),
                      slew_budget_arcsec=rng.randint(6,32)*3600, targets=targets))


def greedy(night):
    legs = leg_matrix(night)
    route = []
    now = spent = score = 0
    last = len(night.targets)
    while True:
        choices = []
        for i,t in enumerate(night.targets):
            leg = legs[last][i]
            if i in route or spent + leg > night.budget:
                continue
            opening = slot(t, now + duration(leg, night.rate))
            if opening is not None:
                choices.append((-t.priority, opening[0] + t.exposure, leg, i))
        if not choices:
            return score, route
        neg, now, leg, last = min(choices)
        route.append(last)
        spent += leg
        score -= neg


def dense(n):
    p = dict(ra_deg=0, dec_deg=0)
    return parse(dict(night_s=5000, start=p, slew_rate_arcsec_s=900,
                      slew_budget_arcsec=648000, targets=[
                          dict(id=f"D{i:02}", pointing=dict(ra_deg=(i*13)%17, dec_deg=(i*7)%13),
                               exposure_s=10, priority=i+1, windows=[[0,5000]]) for i in range(n)]))


def run(destination):
    with (destination/"oracle.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["seed","targets","ordered_subsets","feasible","optimal_priority","greedy_priority",
                         "optimal_finish_s","optimal_slew_arcsec","optimal_route","greedy_route",
                         "expanded_labels","max_front","verified"])
        for seed in range(160):
            night = corpus(seed)
            plan = solve(night)
            verify(night, plan)
            total, valid = check_optimum(night, plan)
            baseline, path = greedy(night)
            writer.writerow([seed,len(night.targets),total,valid,plan["priority"],baseline,plan["finish_s"],
                             plan["slew_arcsec"],"/".join(plan["route"]),"/".join(night.targets[i].id for i in path),
                             plan["search"]["labels_expanded"],plan["search"]["largest_front"],True])
    with (destination/"scaling.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["targets","seconds","admitted","expanded","max_front","priority","outcome"])
        for n in (8,10,12):
            start = time.perf_counter()
            try:
                plan = solve(dense(n))
                stats = plan["search"]
                writer.writerow([n,round(time.perf_counter()-start,4),stats["labels_admitted"],
                                 stats["labels_expanded"],stats["largest_front"],plan["priority"],"optimal"])
            except CapacityError as e:
                writer.writerow([n,round(time.perf_counter()-start,4),"","","","",str(e)])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output_directory", type=Path)
    dest = ap.parse_args().output_directory
    dest.mkdir(parents=True, exist_ok=True)
    run(dest)
