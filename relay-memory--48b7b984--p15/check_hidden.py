"""Audit saved collision histories with a per-element endpoint rule independent of event solver."""
import csv
import json
from collections import Counter
from fractions import Fraction as Q


def read_rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def audit(design_path, directory):
    design=json.loads(design_path.read_text())
    common=Q(design["common_field"])
    alphabet=list(map(Q,design["alphabet"]))
    prepared=read_rows(directory/"paired_probes.csv")
    collisions=read_rows(directory/"collisions.csv")
    estimates=read_rows(directory/"reachable_at_field.csv")
    results=json.loads((directory/"summary.json").read_text())
    for pop,summary in zip(design["populations"],results,strict=True):
        name=pop["name"]
        t=[(Q(r["beta"]),Q(r["alpha"]),Q(r["weight"])) for r in pop["relays"]]
        start=Q(pop["left"][0])
        zero="0"*len(t)
        def update(state,x):
            return "".join("1" if x>=a else "0" if x<=b else s for s,(b,a,w) in zip(state,t))
        def follow(path):
            state=zero
            for x in path:
                state=update(state,Q(x))
            return state
        def magnet(s):
            return sum((1 if v=="1" else -1)*w for v,(_,_,w) in zip(s,t))
        # Relax all shortest distances to a fixed point without the production queue.
        distances={(start,zero):0}
        while True:
            candidate=distances.copy()
            for (_,s),depth in distances.items():
                for target in alphabet:
                    pair=(target,update(s,target))
                    candidate[pair]=min(candidate.get(pair,depth+1),depth+1)
            if candidate==distances:
                break
            distances=candidate
        assert summary["population"]==name
        assert len(distances)==summary["reachable_field_state_pairs"]
        rows=[r for r in estimates if r["population"]==name]
        expected={s for (h,s) in distances if h==common}
        assert len(rows)==len(expected) and {r["bits"] for r in rows}==expected
        counts=Counter(magnet(s) for s in expected)
        for r in rows:
            s=r["bits"]
            path=r["shortest_drive"].split()
            assert follow(path)==s and Q(path[-1])==common
            assert Q(r["M"])==magnet(s) and counts[magnet(s)]==int(r["equal_M_class_size"])
            assert len(path)-1==distances[common,s]
        observed=[r for r in prepared if r["population"]==name]
        assert len(observed)==len(design["probes"])+1
        assert [Q(r["field"]) for r in observed]==[common]+list(map(Q,design["probes"]))
        for r in observed+[r for r in collisions if r["population"]==name]:
            h=Q(r["field"])
            more=[h] if r["phase"]=="probe" else []
            l=follow((r["left_drive"].split() if "left_drive" in r else pop["left"])+more)
            rr=follow((r["right_drive"].split() if "right_drive" in r else pop["right"])+more)
            mid=sum(w*(int(h>=a)+int(h>b)-1) for b,a,w in t)
            assert (l,rr)==(r["left_bits"],r["right_bits"])
            assert Q(r["left_M"])==magnet(l) and Q(r["right_M"])==magnet(rr)
            assert Q(r["abs_delta_M"])==abs(magnet(l)-magnet(rr))
            assert int(r["hamming"])==sum(x!=y for x,y in zip(l,rr))
            assert Q(r["left_baseline_error"])==abs(magnet(l)-mid)
            assert Q(r["right_baseline_error"])==abs(magnet(rr)-mid)
        pairs=sum(n*(n-1)//2 for n in counts.values())
        collision_raw=[r for r in collisions if r["population"]==name]
        assert len(collision_raw)==pairs*(1+len(design["probes"]))
        assert summary["equal_M_distinct_state_pairs"]==pairs
    assert [s["equal_M_distinct_state_pairs"] for s in results]==[1,1,0]
    assert [s["example_first_distinguishing_probe"] for s in results]==["3","3",None]
    print("Independent endpoint oracle matched all paired probes, reachable sets and shortest paths.")
