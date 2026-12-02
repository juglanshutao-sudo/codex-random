"""Produce stable tables and inspectable paths for the frozen paired design."""
import csv
import json
from dataclasses import asdict
from pathlib import Path
from statistics import median

from cases import family, random_case
from oracles import all_pairs
from schedule import indexed, plain_wis, solve, value


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")


def case_data(jobs, setup):
    return {"setup": setup, "jobs": [asdict(j) for j in jobs]}


def table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows):
    out = []
    for density in ["dense", "sparse"]:
        for scale in [0, 1, 3]:
            group = [r for r in rows if r["density"] == density and r["scale"] == scale]
            for method in ["repair", "density_insert", "weight_insert"]:
                regrets = [(r["exact"]-r[method])/r["exact"] for r in group]
                out.append(dict(density=density, scale=scale, method=method, cases=len(group),
                                hits=sum(g == 0 for g in regrets),
                                median_gap_pct=round(100*median(regrets), 4),
                                worst_gap_pct=round(100*max(regrets), 4),
                                worst_seed=group[regrets.index(max(regrets))]["seed"]))
    return out


def experiment(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    # Refuse accidental replacement of user files. Reproduction uses a fresh or empty directory.
    if any(directory.iterdir()):
        raise ValueError("study output directory must be empty")
    rows = []
    fullpaths = []
    for density, horizon in [("dense", 48), ("sparse", 144)]:
        for seed in range(24):
            last = None
            for scale in [0, 1, 3]:
                jobs, matrix = random_case(seed, horizon=horizon, scale=scale)
                result = solve(jobs, matrix)
                schedules = result["schedules"]
                scores = {k: p["value"] for k, p in schedules.items()}
                opt = scores["exact"]
                assert all_pairs(jobs, matrix) == opt
                assert scores["repair"] <= opt <= result["relaxed_upper_bound"]
                assert max(scores.values()) == opt
                if last is not None:
                    assert opt <= last
                else:
                    assert opt == scores["repair"] == result["relaxed_upper_bound"]
                last = opt
                rows.append(dict(density=density, seed=seed, scale=scale, exact=opt,
                                 repair=scores["repair"], density_insert=scores["density"],
                                 weight_insert=scores["weight"], relaxed_upper=result["relaxed_upper_bound"]))
                fullpaths.append(dict(density=density, seed=seed, scale=scale, **result))
    table(directory/"paired.csv", rows)
    table(directory/"summary.csv", summarize(rows))
    with (directory/"paths.jsonl").open("w", encoding="utf-8") as f:
        for record in fullpaths:
            f.write(json.dumps(record, separators=(",", ":"))+"\n")
    family_rows = []
    for name in ["premium", "singleton", "bridge"]:
        for m in ([4, 8, 16, 32] if name != "bridge" else [3]):
            jobs, matrix = family(name, m)
            res = solve(jobs, matrix, details=True)
            assert all_pairs(jobs, matrix) == res["schedules"]["exact"]["value"]
            family_rows.append(dict(family=name, slots=m, upper=res["relaxed_upper_bound"],
                                    **{k: p["value"] for k, p in res["schedules"].items()}))
            if m in [8, 3]:
                save_json(directory/f"{name}.json", {"input": case_data(jobs, matrix), **res})
    table(directory/"families.csv", family_rows)
    work = []
    for n in [128, 512, 2048]:
        for c in [2, 8]:
            jobs, matrix = random_case(29, n, c, n*2)
            observed_colors = len({j.color for j in jobs})
            best = value(indexed(jobs, matrix))
            reference = all_pairs(jobs, matrix)
            assert best == reference
            work.append(dict(jobs=n, colors=observed_colors, exact=best, oracle=reference,
                             color_prefix_queries=n*observed_colors,
                             all_pairs_edge_tests=n*(n-1)//2))
    table(directory/"work.csv", work)
    return len(rows), len(family_rows), len(work)
