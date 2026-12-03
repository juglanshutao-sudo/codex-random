"""Run independent and exhaustive offline checks without third-party dependencies."""
from itertools import combinations
import json
from pathlib import Path
from cases import CASES, VOLUMES, public_case
from engine import best_query, candidates, execute, finding, GameError, initial, play, routes

def reference(c, route):
    baseline = dict(zip(c["items"], (c["people"][p] for p in c["initial"])))
    snapshots = []
    for i, letter in enumerate(route):
        clause = c["rounds"][i][0 if letter == "A" else 1]
        when = clause.get("if")
        if when is None or baseline[c["items"][when[0]]] == c["people"][when[1]]:
            op, target, other = clause["op"]
            first = c["items"][target]
            if op == "swap":
                second = c["items"][other]
                baseline = {item: (baseline[second] if item == first else baseline[first] if item == second else p)
                            for item, p in baseline.items()}
            else:
                baseline[first] = c["people"][other]
        snapshots.append([c["people"].index(baseline[key]) for key in c["items"]])
    return snapshots

def invalid(c, state):
    try:
        play(c, state)
    except GameError:
        return
    raise AssertionError("Invalid event stream accepted")

def run():
    for c in CASES:
        rows = routes(c)
        all_observations = {}
        for r in rows:
            trace = execute(c, r)
            assert [s["after"] for s in trace] == reference(c, r)
            all_observations[r] = tuple(finding(c,clue,trace) for clue in c["clues"])
            alternative = dict(c, truth=r)
            volume = next(v for v, answer in VOLUMES[c["id"]].items() if answer == r)
            file = initial(c, volume)
            used = []
            while len(pool := candidates(alternative,used)) > 1:
                cost, i = best_query(alternative,pool,used)
                assert cost <= play(alternative,file)["left"] and i not in used
                file["events"].append(dict(kind="open",clue=i))
                used.append(i)
            file["events"].append(dict(kind="verdict",route=r,owners=trace[-1]["after"]))
            sealed = play(alternative,file)
            assert sealed["verdict"]["won"]
            assert sealed == play(alternative,json.loads(json.dumps(file)))
            assert len(sealed["transcript"]) == len(used)+1
            invalid(alternative,dict(file,events=file["events"]+[{"kind":"hint"}]))
        assert len(set(all_observations.values())) == len(rows)
        fixed = []
        for k in range(1,len(c["clues"])+1):
            for mask in combinations(range(len(c["clues"])),k):
                if len({tuple(vals[i] for i in mask) for vals in all_observations.values()}) == len(rows):
                    fixed.append(sum(c["clues"][i]["cost"] for i in mask))
        adaptive = best_query(c, rows)[0]
        assert adaptive == c["budget"]
        if c["id"] != "watch":
            assert min(fixed) > adaptive
        assert all(len(candidates(c,[i])) > 1 for i in range(len(c["clues"])))
        public = public_case(c)
        assert "truth" not in public and "afterword" not in public and all("query" not in clue for clue in public["clues"])
        f=initial(c); end=execute(c,c["truth"])[-1]["after"]
        for outcome in [dict(route=next(r for r in rows if r!=c["truth"]),owners=end),
                        dict(route=c["truth"],owners=[(end[0]+1)%3,*end[1:]])]:
            assert not play(c,dict(f,events=[dict(kind="verdict",**outcome)]))["verdict"]["won"]
        for arr in [[{"kind":"open","clue":True}], [{"kind":"open","clue":0}]*2,
                    [{"kind":"open","clue":i} for i in range(len(c["clues"]))],
                    [{"kind":"mark","route":"ZZ"}], [{"kind":"verdict","route":rows[0],"owners":[True,1,2]}],
                    [{"kind":"verdict","route":rows[0],"owners":[0]}]]:
            invalid(c, dict(f,events=arr))
        assert not play(c,dict(f,events=[{"kind":"mark","route":rows[0]}]*2))["crossed"]
        assert play(c,dict(f,events=[{"kind":"hint"}]))["left"] == c["budget"]
        print(f"{c['id']}: {len(rows)} histories, every prefix agrees with independent name-map simulation; guided solve in {adaptive} stamps for every possible history; best fixed set {min(fixed)}. Input, scoring and replay pass.")
    c=CASES[0]
    assert execute(c,"AA")[-1]["after"]==execute(c,"BA")[-1]["after"]
    assert len({tuple(execute(c,r)[-1]["after"]) for r in candidates(c,[2])})==3
    print("Pressure: AA and BA share final [1,2,2]. The opened watch wrapper is consistent with three distinct final allocations.")
    print("PASS")

if __name__ == "__main__":
    run()
