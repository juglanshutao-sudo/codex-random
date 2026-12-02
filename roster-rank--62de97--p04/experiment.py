"""Run the registered paired benchmark. Outputs UTF-8 CSV and JSON."""
import argparse
import csv
import itertools
import json
import random
from collections import Counter
from pathlib import Path
from roster import run, replay, stats, oracle, compare, read_json

FAMILIES = ("uniform", "hotspot", "scarcity")


def instance(family, seed):
    rng = random.Random(seed)
    slots = list("ABCDEFGH")
    graph = {"capacity":dict.fromkeys(slots,2),"preferences":{}}
    for i in range(18):
        k = rng.randint(1,5)
        choices = rng.sample(slots,k)
        if family == "hotspot" and i % 4 != 0:
            choices = ["A"] + rng.sample(slots[1:], k-1)
        if family == "scarcity":
            if i < 9:
                choices = [rng.choice(slots[:4])]
            else:
                choices = rng.sample(slots,5)
        graph["preferences"][f"V{i:02}"] = choices
    return graph


def dump(path,obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")


def write_rows(path,rows):
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def small_audit():
    graphs = [
        {"capacity":{"a":1,"b":1},"preferences":{"x":["a","b"],"y":["a"]}},
        {"capacity":{"a":2,"b":1,"c":0},"preferences":{"A":["a","b"],"B":["a"],"C":["a"],"D":["c"],"E":[]}},
        {"capacity":{"a":1,"b":1,"c":1},"preferences":{"0":["a","b"],"1":["b","c"],"2":["a"],"3":["b"]}},
    ]
    audits = []
    for graph in graphs:
        optimal, first_opt = oracle(graph)
        counts=Counter()
        for order in itertools.permutations(graph["preferences"]):
            d=compare(graph,order)
            a,b = (d[s]["metrics"] for s in ("serial","augment"))
            if b["matched"] != optimal or b["first"] > first_opt:
                raise AssertionError("oracle mismatch")
            counts[a["matched"],a["first"],b["first"]] += 1
        audits.append(dict(graph=graph,max_cardinality=optimal,max_first_at_max=first_opt,
                           histogram=[dict(serial_n=k[0],serial_first=k[1],aug_first=k[2],count=v)
                                      for k,v in sorted(counts.items())]))
    return audits


def bench(out):
    out.mkdir(parents=True,exist_ok=True)
    all_rows, individuals, summary = [],[],{}
    witness=None
    for family in FAMILIES:
        sums={name:Counter() for name in ("serial","augment")}
        diffs=Counter()
        for seed in range(40):
            graph=instance(family,seed)
            pref=graph["preferences"]
            successes={name:Counter() for name in sums}
            for priority_seed in range(16):
                order=list(pref)
                random.Random(priority_seed).shuffle(order)
                row=dict(family=family,instance=seed,priority=priority_seed)
                for name in sums:
                    m,trace=run(graph,order,name=="augment")
                    if replay(graph,order,trace)!=m:
                        raise AssertionError("failed replay")
                    s=stats(graph,m)
                    successes[name].update(m.keys())
                    sums[name].update(s)
                    row.update({name+"_"+k:v for k,v in s.items()})
                dn=row["augment_matched"]-row["serial_matched"]
                df=row["augment_first"]-row["serial_first"]
                diffs[dn,df]+=1
                if dn>0 and df<0 and witness is None:
                    witness=dict(family=family,instance=seed,priority_seed=priority_seed,
                                 graph=graph,comparison=compare(graph,order))
                all_rows.append(row)
            for p,choices in pref.items():
                individuals.append(dict(family=family,instance=seed,person=p,options=len(choices),
                                        serial_wins=successes["serial"][p],augment_wins=successes["augment"][p],orders=16))
        summary[family]={"paired_orders":640, "mean_more_matched":sum(n*c for (n,f),c in diffs.items())/640,
                         "fewer_first_orders":sum(c for (n,f),c in diffs.items() if f<0),
                         "paired_histogram":[[n,f,c] for (n,f),c in sorted(diffs.items())]}
        for name,s in sums.items():
            summary[family][name]=dict(mean_matched=s["matched"]/640,first_per_population=s["first"]/(640*18),
                mean_assigned_rank=s["rank_sum"]/s["matched"],scarce_win_rate=s["scarce_success"]/s["scarce_n"])
    dump(out/"summary.json",summary)
    dump(out/"counterexample.json",witness)
    dump(out/"exact-small.json",small_audit())
    write_rows(out/"trials.csv",all_rows)
    write_rows(out/"individual.csv",individuals)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    bench(parser.parse_args().out)
