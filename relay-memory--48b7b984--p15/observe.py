"""Reconstruct paired histories, enumerate hidden states and measure independent probes."""
import argparse
import csv
import json
from collections import defaultdict, deque
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from relay import advance, baseline, bits, moment, parse_case, rational, trace, write_csv, write_json


def at(relays, state, before, after):
    for _, state, _, _ in advance(relays, state, before, after):
        pass
    return state


def fields(values):
    return " ".join(map(str, values))


def paired_row(relays, name, phase, h, left, right):
    ml, mr = moment(relays, left), moment(relays, right)
    mid = baseline(relays, h)
    return dict(population=name, phase=phase, field=str(h), left_bits=bits(left),
                right_bits=bits(right), hamming=sum(x != y for x, y in zip(left, right)),
                left_M=str(ml), right_M=str(mr), abs_delta_M=str(abs(ml-mr)),
                baseline=str(mid), left_baseline_error=str(abs(ml-mid)), right_baseline_error=str(abs(mr-mid)))


def probes(relays, name, h, left, right, values):
    yield paired_row(relays, name, "before", h, left, right)
    for target in values:
        yield paired_row(relays, name, "probe", target, at(relays, left, h, target),
                         at(relays, right, h, target))


def reachable(relays, alphabet, start):
    initial = (start, (False,)*len(relays))
    paths = {initial:(start,)}
    pending = deque([initial])
    while pending:
        h, state = pending.popleft()
        for target in alphabet:
            nxt = (target, at(relays, state, h, target))
            if nxt not in paths:
                paths[nxt] = paths[h,state]+(target,)
                pending.append(nxt)
    return paths


def save_rows(path, rows, names):
    # Empty collision sets are valid outcomes and retain the column schema.
    with path.open("w", encoding="utf-8", newline="") as f:
        writer=csv.DictWriter(f, fieldnames=names, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def measure(source, out):
    design=json.loads(source.read_text())
    h=rational(design["common_field"])
    alphabet=tuple(map(rational,design["alphabet"]))
    values=tuple(map(rational,design["probes"]))
    if not alphabet or len(set(alphabet)) != len(alphabet) or h not in alphabet or not values:
        raise ValueError("use a nonempty distinct alphabet including the common field, and nonempty probes")
    summaries, examples, states, collisions, histories = [], [], [], [], []
    for p in design["populations"]:
        name=p["name"]
        relays, left_path, _ = parse_case(dict(relays=p["relays"], drive=p["left"]))
        _, right_path, _ = parse_case(dict(relays=p["relays"], drive=p["right"]))
        if left_path[0]!=right_path[0] or left_path[-1]!=h or right_path[-1]!=h:
            raise ValueError("histories must share their initial field and finish at the common field")
        endpoint_states=[]
        for side, path in [("left",left_path),("right",right_path)]:
            ends,_ = trace(relays,path)
            histories.extend(dict(population=name,side=side,**row) for row in ends)
            endpoint_states.append(tuple(char=="1" for char in ends[-1]["bits"]))
        rows=list(probes(relays,name,h,*endpoint_states,values))
        examples.extend(rows)
        distinct_before = Fraction(rows[0]["abs_delta_M"]) > 0
        first = None if distinct_before else next((r["field"] for r in rows[1:]
                                                   if Fraction(r["abs_delta_M"]) > 0), None)
        paths=reachable(relays,alphabet,left_path[0])
        grouped=defaultdict(list)
        for (field,state),path in paths.items():
            if field==h:
                grouped[moment(relays,state)].append((state,path))
        count=0
        for m, group in sorted(grouped.items()):
            group.sort()
            for state,path in group:
                states.append(dict(population=name,field=str(h),M=str(m),bits=bits(state),
                                   equal_M_class_size=len(group),shortest_drive=fields(path)))
            for (a,pa),(b,pb) in combinations(group,2):
                count+=1
                for row in probes(relays,name,h,a,b,values):
                    collisions.append(dict(left_drive=fields(pa),right_drive=fields(pb),**row))
        summaries.append(dict(population=name, reachable_field_state_pairs=len(paths),
                              reachable_at_common_field=sum(map(len,grouped.values())),
                              distinct_moments=len(grouped),equal_M_distinct_state_pairs=count,
                              example_distinct_before_probe=distinct_before,
                              example_first_distinguishing_probe=first))
    if not summaries:
        raise ValueError("expected at least one population")
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/"prepared_histories.csv",histories)
    write_csv(out/"paired_probes.csv",examples)
    write_csv(out/"reachable_at_field.csv",states)
    save_rows(out/"collisions.csv",collisions,["left_drive","right_drive",*examples[0]])
    write_json(out/"summary.json",summaries)
    return summaries


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    try:
        print(json.dumps(measure(args.design,args.out),indent=2))
    except (ValueError,OSError,KeyError,ZeroDivisionError) as exc:
        parser.exit(2,f"input/output error: {exc}\n")
