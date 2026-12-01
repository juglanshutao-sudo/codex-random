"""Reproduce the preregistered SeatForge finite-market study."""
import argparse
from collections import Counter
from itertools import permutations, product
import gzip
import json
from pathlib import Path
import random
from statistics import mean

from seatforge import Market, MECHANISMS, adjacent, blocks, boston, deferred, describe, parse_market


def line(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"


def panel(seed, demand, capacity):
    rng = random.Random(seed)
    schools = [f"S{j}" for j in range(6)]
    students = [f"P{i:02d}" for i in range(24)]
    choices = {}
    for student in students:
        k = rng.randint(1, 6)
        ranking = list(schools)
        rng.shuffle(ranking)
        concentrate = rng.random() < 0.75
        if demand == "concentrated" and concentrate:
            ranking.remove("S0")
            ranking.insert(0, "S0")
        choices[student] = ranking[:k]
    priorities = {}
    for s in schools:
        priorities[s] = rng.sample(students, len(students))
    return {"students": choices, "capacities": dict.fromkeys(schools, capacity), "priorities": priorities}


def stable_oracle(market):
    """Scan feasible allocations directly, independently of both proposal implementations."""
    allocations = []
    for seating in product(*(p + (None,) for p in market.prefs)):
        if any(seating.count(s) > q for s, q in enumerate(market.seats)):
            continue
        stable = True
        for i, order in enumerate(market.prefs):
            outcome_order = order + (None,)
            preferred = order[:outcome_order.index(seating[i])]
            for s in preferred:
                occupants = [k for k, seat in enumerate(seating) if seat == s]
                higher = sum(market.priority_rank[s][k] < market.priority_rank[s][i] for k in occupants)
                if higher < market.seats[s]:
                    stable = False
                    break
            if not stable:
                break
        if stable:
            allocations.append(seating)
    return allocations


def exhaustive(raw):
    all_lists = ((), (0,), (1,), (0,1), (1,0))
    # Priority permutations here give the inverse rank per student directly.
    priority_orders = tuple(permutations(range(3)))
    counts = Counter(dict.fromkeys(("markets", "da_unstable", "da_suboptimal", "da_gain_markets",
                                    "ia_first_choice_failures", "ia_unstable", "ia_gain_markets",
                                    "block_classifier_errors", "feasibility_errors"), 0))
    counts_by_rule = {name: Counter() for name in MECHANISMS}
    for prefs in product(all_lists, repeat=3):
        for ranks in product(priority_orders, repeat=2):
            m = Market(("A","B","C"), ("X","Y"), prefs, (1,1), ranks)
            stable = stable_oracle(m)
            a, d = boston(m, prefs), deferred(m, prefs)
            ia, da = adjacent(m, boston, a), adjacent(m, deferred, d)
            counts["markets"] += 1
            counts["da_unstable"] += d not in stable
            counts["ia_unstable"] += a not in stable
            counts["da_suboptimal"] += any((p + (None,)).index(d[i]) > (p + (None,)).index(other[i])
                                           for other in stable for i,p in enumerate(prefs))
            counts["da_gain_markets"] += da["profitable_students"] > 0
            counts["ia_gain_markets"] += ia["profitable_students"] > 0
            first_ia = sum(bool(p) and p[0] == a[i] for i,p in enumerate(prefs))
            first_da = sum(bool(p) and p[0] == d[i] for i,p in enumerate(prefs))
            counts["ia_first_choice_failures"] += first_ia < first_da
            row = {"prefs": prefs, "priority_ranks": ranks, "boston": a, "deferred": d,
                   "stable_count": len(stable), "ia_unstable": a not in stable,
                   "da_unstable": d not in stable, "ia_adjacent": ia, "da_adjacent": da}
            for rule, outcome, audit in (("boston", a, ia), ("deferred", d, da)):
                invalid = (any(outcome.count(s) > q for s,q in enumerate(m.seats))
                           or any(s is not None and s not in prefs[i] for i,s in enumerate(outcome)))
                counts["feasibility_errors"] += invalid
                counts["block_classifier_errors"] += bool(blocks(m,outcome)) != (outcome not in stable)
                counts_by_rule[rule].update({k:v for k,v in audit.items() if k != "gains"})
            raw.write(line(row).encode())
    return {**counts, "adjacent_counts": counts_by_rule}


def seeded(raw):
    paired = {}
    cells = {}
    conditions = {"da_blocks": 0, "da_profitable_reports": 0, "boston_first_choice_failures": 0}
    for seed in range(1,31):
        for cap in (4,3):
            fractions = {}
            for demand in ("diffuse","concentrated"):
                source = panel(seed, demand, cap)
                market = parse_market(source)
                reports = {name: describe(market, rule) for name, rule in MECHANISMS.items()}
                raw.write(line({"seed": seed, "demand": demand, "seats_each": cap,
                                "market": source, "reports": reports}))
                conditions["da_blocks"] += len(reports["deferred"]["blocking_pairs"])
                conditions["da_profitable_reports"] += reports["deferred"]["adjacent"]["profitable_reports"]
                conditions["boston_first_choice_failures"] += reports["boston"]["first_choices"] < reports["deferred"]["first_choices"]
                for name, out in reports.items():
                    key = f"{cap}/{demand}/{name}"
                    cell = cells.setdefault(key, Counter())
                    cell.update({k:out[k] for k in ("students","listed_edges","first_choices","unmatched")})
                    cell.update({k:v for k,v in out["adjacent"].items() if k != "gains"})
                    cell["blocking_pairs"] += len(out["blocking_pairs"])
                    cell["unstable_markets"] += bool(out["blocking_pairs"])
                    cell["gain_markets"] += out["adjacent"]["profitable_students"] > 0
                    cell["markets"] += 1
                    cell["outside_inclusive_rank_sum"] += round(out["mean_outside_inclusive_rank"] * out["students"])
                    for j,n in enumerate(out["assigned_rank_counts"], 1):
                        cell[f"rank_{j}"] += n
                audit = reports["boston"]["adjacent"]
                fractions[demand] = audit["profitable_students"] / audit["eligible_students"]
            paired.setdefault(cap, []).append(fractions["concentrated"] - fractions["diffuse"])
    effects = {}
    for cap, differences in paired.items():
        rng = random.Random(811)
        sample = sorted(mean(rng.choices(differences,k=len(differences))) for _ in range(10000))
        effects[cap] = {"mean_difference": mean(differences), "bootstrap_95pct": [sample[249],sample[9749]],
                        "positive_seeds": sum(d>0 for d in differences), "tied_seeds": differences.count(0),
                        "negative_seeds": sum(d<0 for d in differences), "differences": differences}
    return {"cells":cells, "paired":effects, "h1_pass":effects[4]["mean_difference"]>=0.10,
            "sanity_counts": conditions}


def run(folder):
    folder.mkdir(exist_ok=True, parents=True)
    with (folder/"exhaustive.jsonl.gz").open("wb") as fp:
        with gzip.GzipFile(filename="", fileobj=fp, mode="wb", mtime=0) as compressed:
            exact = exhaustive(compressed)
    with (folder/"panel.jsonl").open("w", encoding="utf-8") as fp:
        simulated = seeded(fp)
    summary = {"exhaustive": exact, "panel": simulated}
    (folder/"summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True)+"\n")
    print(json.dumps({"markets": exact["markets"], "primary": simulated["paired"][4],
                      "h1_pass": simulated["h1_pass"], "sanity": simulated["sanity_counts"]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
