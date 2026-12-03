"""Rebuild the full n=6, k=3 census. Output only to the named directory."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from margin import audit, bounds, hits, read_case


def allocations(total, slots):
    if slots == 1:
        yield (total,)
        return
    for first in range(total+1):
        for tail in allocations(total-first, slots-1):
            yield (first,)+tail


def oracle_groups(n):
    groups = defaultdict(list)
    for table in allocations(n,9):
        rows = tuple(sum(table[i:i+3]) for i in (0,3,6))
        cols = tuple(sum(table[j::3]) for j in range(3))
        groups[rows,cols].append(table)
    return groups


def census(out):
    out.mkdir(parents=True, exist_ok=True)
    n = 6
    groups = oracle_groups(n)
    totals = Counter()
    gap_hist = Counter()
    with (out/"census.csv").open("w",newline="") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(("actual","predicted","feasible_tables","min_correct","max_correct","baseline_cell","baseline_worst","best_cells","best_worst","candidate_worst_row_major"))
        for (rows,cols),tables in sorted(groups.items()):
            case = read_case({"labels":["A","B","C"],"actual":list(rows),"predicted":list(cols)})
            lo,hi = bounds(case)
            traces = [t[0]+t[4]+t[8] for t in tables]
            oracle = min(traces),max(traces)
            closed = max(0,max(r+c-n for r,c in zip(rows,cols))),sum(min(r,c) for r,c in zip(rows,cols))
            if lo not in tables or hi not in tables or (hits(lo,3),hits(hi,3)) != oracle or closed != oracle:
                raise RuntimeError(f"endpoint disagreement: {rows} {cols}")
            result = audit(case)
            worsts = []
            for idx,candidate in enumerate(result["all_candidates"]):
                conditional = defaultdict(list)
                for table,trace in zip(tables,traces):
                    conditional[table[idx]].append(trace)
                by_count = {v:max(ts)-min(ts) for v,ts in conditional.items()}
                width = max(by_count.values())
                if candidate["worst_width"] != width or by_count[candidate["possible_count_at_worst"]] != width:
                    raise RuntimeError(f"audit disagreement: {rows} {cols} {idx}")
                worsts.append(width)
            b = result["max_diagonal_baseline"]
            base = b["worst_width"]
            best = min(worsts)
            gap_hist[base-best]+=1
            totals["feasible_tables"] += len(tables)
            totals["pairs"] += 1
            totals["compared_candidates"] += 9
            totals["ambiguous_margins"] += int(oracle[0]<oracle[1])
            totals["solved_by_one_query"] += int(oracle[0]<oracle[1] and best==0)
            join = lambda seq: " ".join(map(str,seq))
            writer.writerow((join(rows),join(cols),len(tables),*oracle,b["actual"]+b["predicted"],base,
                join(c["actual"]+c["predicted"] for c in result["best_cells"]),best,join(worsts)))
    summary = dict(totals,baseline_minus_minimax_width=dict(sorted(gap_hist.items())))
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    census(parser.parse_args().output)
