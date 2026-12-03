"""Analyze a measured ±1 run sheet, stage by stage, without reading simulation coefficients."""
import argparse
import csv
import json
import math
from pathlib import Path
from bench import contrasts, estimate, geometry, matrix
from itertools import combinations
from oracle import verify
from foldover import write_report


def read_sheet(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        reader = csv.DictReader(stream)
        headers = reader.fieldnames or []
        factors = sorted(key for key in headers if len(key)==1 and 'A' <= key <= 'Z')
        required = {"block","y",*factors}
        if not 1 <= len(factors) <= 7 or set(headers) != required or len(headers) != len(required):
            raise ValueError("CSV requires block,y and 1..7 distinct uppercase factor headers")
        blocks = []
        seen = set()
        for number,record in enumerate(reader,2):
            label = (record["block"] or "").strip()
            if not label or None in record or any(record[key] is None for key in required):
                raise ValueError(f"row {number}: missing or extra field")
            if not blocks or blocks[-1][0] != label:
                if label in seen:
                    raise ValueError(f"row {number}: each block must be contiguous")
                blocks.append((label,[],[]))
                seen.add(label)
            try:
                row = {f:int(record[f]) for f in factors}
                y = float(record["y"])
            except ValueError as exc:
                raise ValueError(f"row {number}: invalid factor or response") from exc
            if set(row.values()) - {-1,1} or not math.isfinite(y):
                raise ValueError(f"row {number}: expected ±1 factor levels and finite y")
            blocks[-1][1].append(row)
            blocks[-1][2].append(y)
    if not blocks:
        raise ValueError("run sheet is empty")
    return factors, blocks


def attribution(path, focus):
    factors, blocks = read_sheet(path)
    terms = ["1",*factors,*("".join(pair) for pair in combinations(factors,2))]
    if not focus or len(set(focus)) != len(focus) or set(focus)-set(terms):
        raise ValueError("focus must contain distinct known model terms")
    cumulative_x, cumulative_y, stages = [], [], []
    for label,rows,y in blocks:
        x = matrix(rows,terms)
        cumulative_x.extend(x)
        cumulative_y.extend(y)
        info,pivots = geometry(cumulative_x,terms)
        fitted = estimate(cumulative_x,terms,cumulative_y,info,pivots)
        marginal = contrasts(x,y,terms)
        stages.append({
            "block":label, "new_runs":len(rows), "total_runs":len(cumulative_x),
            "rank":info["rank"], "working_terms":len(terms),
            "block_contrast":{t:marginal[t] for t in focus},
            "cumulative_ols":{t:fitted.get(t) for t in focus},
            "rank_after_removing":{t:verify(cumulative_x,terms,t,info) for t in focus},
            "aliases_touching_focus":[g for g in info["signed_aliases"]
                                      if any(term[1:] in focus for term in g)]
        })
    return {"factors":factors, "focus":focus, "stages":stages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    parser.add_argument("--focus",required=True,help="comma-separated terms, e.g. A,BD,CE")
    parser.add_argument("-o","--output",type=Path)
    args = parser.parse_args()
    try:
        report = attribution(args.csv,[s.strip() for s in args.focus.split(",")])
        body = json.dumps(report,indent=2,allow_nan=False)+"\n"
        if args.output:
            write_report(args.output,body,[args.csv])
        else:
            print(body,end="")
    except (ValueError,OSError,csv.Error,OverflowError) as exc:
        parser.exit(2,f"attribution: {exc}\n")


if __name__=="__main__":
    main()
