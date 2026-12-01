"""Verify a downloaded Flip Service ticket independently using Python only."""
import argparse
from collections import deque
import json
from pathlib import Path


def apply(stack, depth):
    if type(depth) is not int or not 1 <= depth <= len(stack):
        raise ValueError("illegal flip")
    return tuple(-value for value in reversed(stack[:depth])) + stack[depth:]


def check(doc):
    if not isinstance(doc,dict) or doc.get("format") != "flip-service/1":
        raise ValueError("unknown certificate format")
    for field in ("initial","final","moves","shortest"):
        if not isinstance(doc.get(field),list) or any(type(v) is not int for v in doc[field]):
            raise ValueError(f"invalid {field}")
    start=tuple(doc["initial"])
    size=len(start)
    goal=tuple(range(1,size+1))
    if not 3 <= size <= 6 or sorted(map(abs,start)) != list(goal):
        raise ValueError("invalid plate stack")
    if type(doc.get("ticket")) is not int or not 1 <= doc["ticket"] <= 999999:
        raise ValueError("invalid ticket number")
    budget=doc.get("budget")
    if type(budget) is not int or budget<0 or len(doc["moves"])>budget:
        raise ValueError("invalid flip allowance")
    state=start
    for step in doc["moves"]:
        if state == goal:
            raise ValueError("move after service")
        state=apply(state, step)
    result="served" if state==goal else "late" if len(doc["moves"])==budget else "open"
    if list(state)!=doc["final"] or result!=doc.get("result"):
        raise ValueError("played line disagrees with reported state")
    queue=deque([goal])
    distances={goal: 0}
    while queue:
        state=queue.popleft()
        for k in range(1,size+1):
            nxt=apply(state,k)
            if nxt not in distances:
                distances[nxt] = distances[state]+1
                queue.append(nxt)
    d=distances[start]
    if type(doc.get("minimum")) is not int or doc["minimum"]!=d or len(doc["shortest"])!=d:
        raise ValueError("minimum length does not match BFS")
    state=start
    for step in doc["shortest"]: state=apply(state,step)
    if state!=goal: raise ValueError("shortest line did not reach the target")
    if "strategy" in doc:
        state=start
        expected=[]
        for i, step in enumerate(doc["moves"]):
            options=[k for k in range(1,size+1) if distances[apply(state,k)]<distances[state]]
            nxt=apply(state,step)
            expected.append(dict(depth=step,before=distances[state],after=distances[nxt],
                extra=1+distances[nxt]-distances[state],optimalDepths=options,
                immediateInverse=(i>0 and doc["moves"][i-1]==step)))
            state=nxt
        # JSON has distinct booleans and integers, despite Python's True == 1.
        if json.dumps(expected,sort_keys=True)!=json.dumps(doc["strategy"],sort_keys=True):
            raise ValueError("strategy trace disagrees with independent graph")
    return f"Ticket {doc['ticket']}: {result}, {len(doc['moves'])}/{budget} spent, shortest {d}."

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticket",type=Path)
    args=parser.parse_args()
    try: print(check(json.loads(args.ticket.read_text())))
    except (ValueError,OSError) as exc: parser.exit(1,f"Invalid ticket: {exc}\n")
