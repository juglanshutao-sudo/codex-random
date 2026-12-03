"""Exhaustive independent reference for the included scores."""
import itertools
import json
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from game import Invalid, Level, load_tape, read_book


def independent(level, before, increments):
    """Fire all currently eligible stations once per wave using edge incidence."""
    sites, edges = level.sites, level.row["edges"]
    content = dict(zip(sites, before))
    tally = Counter()
    for s in increments:
        content[s] += 1
    degrees = {s: sum(s in pair for pair in edges) for s in sites}
    sink, simultaneous = 0, False
    while True:
        active = [s for s in sites if content[s] >= degrees[s]]
        if not active:
            return tuple(content.values()), sink, tuple(tally[s] for s in sites), simultaneous
        simultaneous |= len(active)>1
        for s in active:
            tally[s] += 1
            for a,b in edges:
                if s in (a,b):
                    other = a if b==s else b
                    content[s] -= 1
                    if other == "S":
                        sink += 1
                    else:
                        content[other] += 1


def legal_words(sites, bag, limit, prefix=""):
    if not limit:
        yield prefix
        return
    for i,s in enumerate(sites):
        if bag[i]:
            new = list(bag)
            new[i] -= 1
            yield from legal_words(sites, new, limit-1, prefix+s)


def reject(function, *args):
    try:
        function(*args)
    except Invalid:
        return
    raise AssertionError("bad input was accepted")


def main():
    book = read_book()
    report = {}
    for level in book.values():
        runs, burns, multi, diff = 0, 0, 0, 0
        sink_neighbors = [a if b=="S" else b for a,b in level.row["edges"] if "S" in (a,b)]
        for board in itertools.product(*(range(d) for d in level.deg)):
            rec = level.burning(board)["recurrent"]
            result, _, fires, _ = independent(level,board,sink_neighbors)
            assert rec == (result==board and all(f==1 for f in fires))
            burns += 1
            for i,s in enumerate(level.sites):
                fifo = level.stabilize(board,i)
                lifo = level.stabilize(board,i,True)
                ref = independent(level, board, s)
                assert fifo[:3] == lifo[:3] == ref[:3]
                assert sum(board)+1 == sum(fifo[0])+fifo[1]
                assert all(0<=c<d for c,d in zip(fifo[0],level.deg))
                runs+=1;multi+=ref[3];diff+=fifo[3]!=lifo[3]
        wins, melodic, words, same_spectrum = [],0,0,[]
        inventory_routes, all_routes = [], []
        for word in legal_words(level.sites,level.bag,len(level.score)):
            board, melody = level.initial, []
            for s in word:
                board, lost, _, _= independent(level,board,s)
                melody.append(lost)
            words+=1
            goal_ok = board in level.goals
            melody_ok = tuple(melody) == level.score
            result, _, fires, _ = independent(level,board,sink_neighbors)
            is_recurrent = result == board and all(f==1 for f in fires)
            if melody_ok:
                melodic+=1
                if goal_ok:
                    if not level.burn_gate or is_recurrent:
                        wins.append(word)
                    inventory_routes.append(dict(word=word,board=board,
                        melody=melody,goal_match=level.goals.index(board)+1,
                        burn=level.burning(board),status=level.state(list(word))["status"]))
                else:
                    same_spectrum.append([word,board])
            if len(level.goals)>1:
                all_routes.append(dict(word=word,board=board,melody=melody,
                    melody_ok=melody_ok,stock_ok=goal_ok,recurrent=is_recurrent))
        bwe, prefixes = level.completions([])
        assert sorted(wins)==sorted(bwe) and wins
        assert len(wins)==level.hint([])["count"]
        tape=level.pack(list(wins[0]))
        assert load_tape(book,json.loads(json.dumps(tape)))[1]["status"]=="won"
        report[level.id]=dict(all_stable_deposits=runs,burn_boards=burns,simultaneous_cases=multi,
                              distinct_trace_orders=diff,all_legal_words=words,melody_matches=melodic,
                              shortest_length=len(level.score),solutions=wins,
                              explored_prefixes=prefixes,wrong_terminal_example=same_spectrum[:1],
                              sample_turns=level.state(list(wins[0]))["turns"])
        if len(level.goals)>1:
            without_gate = Level(dict(level.row,burn_gate=False))
            ungated, _ = without_gate.completions([])
            assert sorted(ungated) == sorted(r["word"] for r in inventory_routes)
            report[level.id].update(gate_off_wins=ungated,inventory_routes=inventory_routes,
                                    exhaustive_words=all_routes)
    extra = book["embers"]
    assert report["embers"]["gate_off_wins"] == ["EEEB","EEED"]
    assert report["embers"]["solutions"] == ["EEEB"]
    assert extra.state(list("EEED"))["goal_match"] == 2
    assert extra.state(list("EEED"))["burning"]["blocked"] == list("BCDE")
    assert extra.hint(list("EEE"))["next"] == ("B",)
    assert extra.state(list("EEEB"))["burning"]["layers"] == [[s] for s in "ABCDE"]
    for value in ([],False,[[1]],[[0,0,0,0,3]],[[0,0,0,0,0]]*2):
        reject(Level,dict(extra.row,goals=value))
    reject(Level,dict(extra.row,goal=[0,0,0,0,0]))
    swapped=Level(dict(extra.row,goals=list(reversed(extra.row["goals"]))))
    assert swapped.signature == extra.signature
    changed=Level(dict(extra.row,goals=extra.row["goals"][:1]))
    reject(load_tape,{extra.id:changed},extra.pack(list("EEE")))
    legacy=json.loads((ROOT/"examples/counter-three-beats.json").read_text())
    assert len(load_tape(book,legacy)[1]["turns"]) == 3
    first=next(iter(book.values()))
    assert first.state(["B"])["status"]=="lost"
    reject(first.state,["B","A"]);reject(first.state,["A","A"]);reject(first.state,["Z"])
    reject(first.state,{});reject(first.state,[None]);reject(first.state,["A","B","A"])
    tape=first.pack(["A"]);reject(load_tape,book,dict(tape,rules="old"))
    reject(load_tape,book,dict(tape,level=[]));reject(load_tape,book,dict(tape,moves=["Z"]))
    reject(load_tape,book,{})
    for change in ({"edges":[["A","S"]]}, {"initial":[2,0]}, {"bag":[0,0]},
                   {"edges":[["A","B"],["B","A"]]}, {"positions":[[1,2]]}):
        reject(Level,dict(first.row,**change))
    assert sum(r["distinct_trace_orders"] for r in report.values())>0
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
