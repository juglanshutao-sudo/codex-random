"""Verify every distance and result against the independent path oracle's successors."""
import itertools
import json
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from oracle import truth
from railway import FACES, HOME, NORTH, SOUTH, State, read_score
from tablebase import LESSONS, exercise, table


def audit():
    values=table()
    all_states=[]
    for count in (0,1,2):
        for sites in itertools.combinations(range(9),count):
            for faces in itertools.product(FACES,repeat=count):
                board=[""]*11
                for site,face in zip(sites,faces):
                    board[site]=face
                all_states.extend(State(3,tuple(board),s) for s in (SOUTH,NORTH))
    assert set(values)==set(all_states)
    edge_count=0
    for s in all_states:
        children=set()
        for _,_,tiles,side in truth(s):
            children.add(None if any(tiles[-2:]) else State(3,tiles,side))
        edge_count+=len(children)
        replies=[("L",0) if child is None else values[child] for child in children]
        losing=[d for v,d in replies if v=="L"]
        if not replies:
            expected=("L",0)
        elif losing:
            expected=("W",1+min(losing))
        elif all(v=="W" for v,_ in replies):
            expected=("L",1+max(d for _,d in replies))
        else:
            assert any(v=="D" for v,_ in replies)
            expected=("D",None)
        assert expected==values[s],(s,expected,values[s])
    counts=dict(sorted(Counter(v for v,_ in values.values()).items()))
    assert counts=={"D":1242,"L":256,"W":1204}
    lessons={}
    for key in LESSONS:
        lesson=exercise(key)
        assert any(a["best"] for a in lesson["answers"])
        initial=read_score({"format":"rebound/1","opening":lesson["opening"],"moves":[]}).initial
        assert len(lesson["answers"])==len(truth(initial))
        for a in lesson["answers"]:
            moves=a["line"]["moves"]
            m=read_score({"format":"rebound/1","opening":lesson["opening"],"moves":moves})
            assert m.result==a["line"]["result"]
            assert moves[0]==a["path"]
            if a["outcome"]=="D":
                assert m.result=="draw-repetition" and m.seen[m.state]==3
            else:
                assert a["distance"]==len(moves)
                assert m.result.startswith(m.initial.side)==(a["outcome"]=="W")
                for i,state in enumerate(m.positions[1:-1],1):
                    assert values[state][1]==len(moves)-i
        lessons[key]={"opening":lesson["opening"],"best":next(a for a in lesson["answers"] if a["best"]),
                      "first_move_outcomes":[{k:a[k] for k in ("path","relays","outcome","distance","best")} for a in lesson["answers"]]}
    twins=lessons["twins"]["first_move_outcomes"]
    pair={tuple(a["path"]):(a["outcome"],a["distance"]) for a in twins}
    assert pair[("A1","A2")]==("L",6)
    assert pair[("A1","B1","B2","A2")]==("W",5)
    sample=read_score(json.loads((HOME/"examples/proven-win.json").read_text()))
    assert sample.result=="north-arrival" and len(sample.record)==5
    return {"fresh_openings":len(values),"unique_successor_edges_per_state_summed":edge_count,
            "oracle_bellman_mismatches":0,"outcomes":counts,
            "maximum_decisive_distance":max(d for _,d in values.values() if d is not None),
            "lessons":lessons}


if __name__=="__main__":
    print(json.dumps(audit(),ensure_ascii=False,indent=2))
