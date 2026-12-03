"""Exact 3x3 fresh-opening outcomes and public, replayable tactics exercises."""
from functools import lru_cache
from itertools import combinations, product
from railway import FACES, Match, NORTH, SOUTH, State, arrive, goal, named, runs, setup

WIN, LOSS, DRAW = "W", "L", "D"


def positions():
    for count in range(3):
        for cells in combinations(range(9), count):
            for faces in product(FACES, repeat=count):
                tiles = [""]*11
                for cell, face in zip(cells, faces):
                    tiles[cell] = face
                for side in (SOUTH, NORTH):
                    yield State(3, tuple(tiles), side)


@lru_cache(maxsize=1)
def table():
    """Compute attractor layers; None is a virtual terminal loss for the next player."""
    resolved = {None:(LOSS, 0)}
    remaining = {}
    for state in positions():
        nexts = {None if r.path[-1] == goal(state) else arrive(state,r) for r in runs(state)}
        if nexts:
            remaining[state] = nexts
        else:
            resolved[state] = (LOSS,0)
    while remaining:
        layer = {}
        for state, nexts in remaining.items():
            known = [resolved[s] for s in nexts if s in resolved]
            losing = [depth for result,depth in known if result == LOSS]
            if losing:
                layer[state] = (WIN,1+min(losing))
            elif len(known)==len(nexts) and all(result==WIN for result,_ in known):
                layer[state] = (LOSS,1+max(depth for _,depth in known))
        if not layer:
            break
        resolved.update(layer)
        for state in layer:
            del remaining[state]
    del resolved[None]
    resolved.update({state:(DRAW,None) for state in remaining})
    return resolved


def appraise(state, run):
    if run.path[-1] == goal(state):
        return (WIN,1)
    result,depth = table()[arrive(state,run)]
    if result == DRAW:
        return (DRAW,None)
    return (LOSS if result == WIN else WIN,depth+1)


def best_run(state):
    value = table()[state]
    return min((r for r in runs(state) if appraise(state,r)==value),
               key=lambda r:(len(r.path),r.path))


def variation(opening, first):
    match = Match(opening)
    paths = []
    step = first
    while not match.result:
        path = named(3,step.path)
        match.play(path)
        paths.append(path)
        if not match.result:
            step = best_run(match.state)
    return {"moves":paths, "result":match.result}


LESSONS = {
    "twins":{
        "title":"同站异途", "size":3, "turn":NORTH,
        "stations":{"A1":"12","B1":"23"},
        "prompt":"北方先手。A1 有两条路线能落到 A2。找出其中能强制取胜的一条。",
        "focus":["A1","A2"]
    },
    "hold":{
        "title":"临界换乘", "size":3, "turn":SOUTH,
        "stations":{"B1":"21","B2":"13"},
        "prompt":"南方先手，局面可以守和。选择一条能持续应对北方攻势的路线。"
    },
    "delay":{
        "title":"最后一班", "size":3, "turn":SOUTH,
        "stations":{"A3":"21","C3":"31"},
        "prompt":"南方先手，北方已有强制胜势。选择一条能让对方最晚获胜的路线。"
    }
}


def exercise(key):
    lesson = LESSONS[key]
    opening = {k:lesson[k] for k in ("size","turn","stations")}
    state = setup(opening)
    objective = table()[state]
    answers = []
    for run in runs(state):
        value,depth = appraise(state,run)
        path = named(3,run.path)
        focus = not lesson.get("focus") or [path[0],path[-1]]==lesson["focus"]
        answers.append({"path":path,"outcome":value,"distance":depth,"relays":named(3,run.relays),
                        "in_focus":focus,"best":(value,depth)==objective and focus,
                        "line":variation(opening,run)})
    return {"id":key,"opening":opening,"title":lesson["title"],"prompt":lesson["prompt"],
            "outcome":objective[0],"distance":objective[1],"answers":answers}
