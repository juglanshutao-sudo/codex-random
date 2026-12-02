"""Validate the Boston reachability criterion and quantify restricted-report sensitivity."""
import argparse
from collections import Counter
import gzip
from itertools import permutations, product
import json
from pathlib import Path
import random
from statistics import mean

from seatforge import Market, boston, frontier, parse_market
from study import line, panel


def test_markets():
    names, schools = ("A","B","C"), ("X","Y")
    lists = ((),(0,),(1,),(0,1),(1,0))
    orders = tuple(permutations(range(3)))
    for prefs in product(lists, repeat=3):
        for ranks in product(orders, repeat=2):
            yield "exhaustive", Market(names, schools, prefs, (1,1), ranks)

    # Independent reviewer's published generator, extended to all partial reports.
    rng = random.Random(417711)
    for _ in range(400):
        prefs = tuple(tuple(rng.sample(range(3), rng.randrange(4))) for _ in range(4))
        orders = [rng.sample(range(4),4) for _ in range(3)]
        seats = tuple(rng.randrange(3) for _ in orders)
        ranks = tuple(tuple(order.index(i) for i in range(4)) for order in orders)
        yield "reviewer_stream", Market(tuple(map(str,range(4))), tuple(map(str,range(3))),
                                       prefs, seats, ranks)


def greedy_placement(market, reports):
    """Round-number/priority edge order provides a separate IA simulator."""
    edges = sorted((pos,s,market.priority_rank[s][i],i)
                   for i,ranking in enumerate(reports) for pos,s in enumerate(ranking))
    result = [None]*len(reports)
    seats_left = list(market.seats)
    for _,school,_,i in edges:
        if result[i] is None and seats_left[school]:
            result[i] = school
            seats_left[school] -= 1
    return result


def oracle_stream(raw):
    totals = {}
    for group,m in test_markets():
        total = totals.setdefault(group, Counter())
        total["markets"] += 1
        actual = frontier(m)
        direct = greedy_placement(m, m.prefs)
        options = [report for n in range(len(m.schools)+1)
                   for report in permutations(range(len(m.schools)),n)]
        row = {"sample":group,"index":total["markets"]-1,"prefs":m.prefs,
               "priority_ranks":m.priority_rank,"seats":m.seats,"observations":[]}
        for i,student in enumerate(m.students):
            profile = actual["students"][student]
            observed = set()
            changed = list(m.prefs)
            for ranking in options:
                changed[i] = ranking
                observed.add(greedy_placement(m,changed)[i])
            actual_ids = [name for s,name in enumerate(m.schools) if s in observed]
            best = next((s for s in m.prefs[i] if s in observed), None)
            best_id = None if best is None else m.schools[best]
            reported = profile["witness_report"]
            changed[i] = tuple(m.schools.index(name) for name in reported)
            realized = greedy_placement(m,changed)[i]
            distinct = profile["attainable_schools"]
            failures = []
            if distinct != actual_ids or profile["outside_attainable"] != (None in observed):
                failures.append("reachable_set")
            if profile["best_acceptable"] != best_id or realized != best:
                failures.append("best_or_certificate")
            assigned_id = None if direct[i] is None else m.schools[direct[i]]
            if profile["truthful_assignment"] != assigned_id:
                failures.append("truthful_assignment")
            total.update({"students":1,"reports":len(options),"failures":len(failures),
                          "full_gains":int(profile["profitable"]),
                          "missed_gains":int(profile["gain_missed_by_adjacent_audit"])})
            row["observations"].append({"student":student,"oracle_reachable":actual_ids,
                                        "oracle_outside":None in observed,"oracle_best":best_id,
                                        "predicted_reachable":distinct,"failures":failures})
        raw.write(line(row).encode())
    return totals


def panel_study(raw):
    cells = {}
    effects = {}
    checks = Counter()
    for cap in (3,4):
        differences = []
        for seed in range(1,31):
            rates = {}
            for demand in ("diffuse","concentrated"):
                source = panel(seed,demand,cap)
                m = parse_market(source)
                result = frontier(m)
                counts = cells.setdefault(f"{cap}/{demand}",Counter())
                counts.update({"students":len(m.students),"markets":1,
                               "eligible":result["eligible_students"],
                               "adjacent":result["adjacent_profitable_students"],
                               "full":result["full_profitable_students"]})
                counts["missed"] += sum(row["gain_missed_by_adjacent_audit"] for row in result["students"].values())
                rates[demand] = result["full_profitable_students"]/result["eligible_students"]
                errors = []
                for i,student in enumerate(m.students):
                    profile = result["students"][student]
                    reports = list(m.prefs)
                    reports[i] = tuple(m.schools.index(s) for s in profile["witness_report"])
                    assigned = boston(m,reports)[i]
                    school = None if assigned is None else m.schools[assigned]
                    if school != profile["best_acceptable"]:
                        errors.append(student)
                    checks["witnesses"] += 1
                checks["witness_failures"] += len(errors)
                raw.write(line({"seed":seed,"demand":demand,"seats_each":cap,
                                "frontier":result,"witness_failures":errors}).encode())
            differences.append(rates["concentrated"]-rates["diffuse"])
        effects[str(cap)] = {"paired_mean_full_difference":mean(differences),"differences":differences}
    return {"cells":cells,"paired":effects,"checks":checks}


def write_gzip(path, callback):
    with path.open("wb") as plain:
        with gzip.GzipFile(filename="",fileobj=plain,mode="wb",mtime=0) as out:
            return callback(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    folder = parser.parse_args().out
    folder.mkdir(parents=True,exist_ok=True)
    small = write_gzip(folder/"frontier-oracle.jsonl.gz",oracle_stream)
    simulated = write_gzip(folder/"frontier-panel.jsonl.gz",panel_study)
    summary = {"oracle":small,"panel":simulated}
    (folder/"frontier-summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
    print(json.dumps({"oracle":small,"panel_counts":simulated["cells"],"checks":simulated["checks"]},indent=2))
    return int(any(c["failures"] for c in small.values()) or simulated["checks"]["witness_failures"]>0)


if __name__ == "__main__":
    raise SystemExit(main())
