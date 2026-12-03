"""Compare minimum cuts to all masks, with explicit relations as the evaluator."""
from collections import Counter
from itertools import product
import json
from test_stage import Oracle, read
from stage import Stage


def powerset(items):
    for flags in product((False, True), repeat=len(items)):
        yield tuple(item for item, selected in zip(items, flags) if selected)


def independent(obj, keep):
    oracle = Oracle(obj)
    ids = [cue["id"] for rnd in obj["rounds"] for cue in rnd["lines"]]
    original = oracle.replay(ids)
    if original is None:
        return "baseline_dishonest", None
    if not oracle.at(obj["goal"], original, obj["actual"]):
        return "baseline_hidden", None
    candidates = []
    for cut in powerset([key for key in ids if key not in keep]):
        live = oracle.replay(set(ids).difference(cut))
        if live and not oracle.at(obj["goal"], live, obj["actual"]):
            candidates.append(cut)
    if not candidates:
        return "impossible", None
    best = min(candidates, key=lambda cut: (len(cut), [ids.index(x) for x in cut]))
    return "minimum_cut", list(best)


def check(obj, keep):
    expected, ids = independent(obj, keep)
    actual = Stage(obj).min_cut(keep)
    assert (actual["status"], actual.get("omitted")) == (expected, ids), (obj, keep)
    if ids is not None:
        for i, row in enumerate(actual["timeline"]):
            prefix = {**obj, "rounds": obj["rounds"][:i]}
            oracle = Oracle(prefix)
            all_ids = {l["id"] for r in prefix["rounds"] for l in r["lines"]}
            for key, selected in [("original",all_ids),("edited",all_ids.difference(ids))]:
                live = oracle.replay(selected)
                assert set(row[key+"_worlds"]) == live
                assert row[key+"_goal"] == oracle.at(obj["goal"], live, obj["actual"])
    return expected


def audit():
    counts = Counter()
    forms = ["p", ["not","p"], ["K","a","p"], ["not",["K","a","p"]]]
    for split, p0, p1, actual in product((0,1), repeat=4):
        worlds = [dict(id=str(i),true=["p"] if p else [],see={"a":str(i*split)})
                  for i,p in enumerate([p0,p1])]
        for f,g in product(forms, repeat=2):
            cues = [dict(id=str(i),text="cue",says=s) for i,s in enumerate([f,g])]
            for groups in ([cues], [[cues[0]],[cues[1]]]):
                obj = dict(title="toy", agents=["a"], facts=["p"], actual=str(actual),
                           goal=["K","a","p"], worlds=worlds, rounds=[dict(name="r",lines=x) for x in groups])
                for keep in powerset(["0","1"]):
                    counts[check(obj, keep)] += 1
    bell = read("bell-signoff")
    bell_cases = []
    for keep in powerset([l["id"] for r in bell["rounds"] for l in r["lines"]]):
        status = check(bell, keep)
        bell_cases.append(dict(protected=keep,status=status,cut=independent(bell, keep)[1]))
    return dict(two_world_checks=sum(counts.values()), by_result=counts, bell_cases=bell_cases)


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
