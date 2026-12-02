"""Tiny intentionally factorial oracle; no imports from the implementation.

Parse events independently, enumerate pending subsets and *all* permutations,
then evaluate direct sequential contracts. Used only for <=8 operations.
"""
import itertools
import json
from copy import deepcopy


def eq(a, b):
    return json.dumps(a, sort_keys=True, separators=(",", ":")) == json.dumps(b, sort_keys=True, separators=(",", ":"))


def sequential(name, state, call):
    state = deepcopy(state)
    args, fun = call["args"], call["op"]
    if name in ("cas-register", "keyed-register"):
        if fun == "read_many":
            return state, {k: state.get(k) for k in args["keys"]}
        if fun == "write_many":
            state.update(args["values"])
            return state, None
        old = state if name == "cas-register" else state.get(args["key"])
        if fun == "read":
            return state, old
        result = None if fun == "write" else eq(old, args["expected"])
        if fun == "write" or result:
            if name == "cas-register":
                state = args["value"]
            else:
                state[args["key"]] = args["value"]
        return state, result
    if name == "queue":
        if fun == "enqueue":
            state.append(args["value"])
            return state, None
        if not state:
            return state, {"empty": True}
        answer = state[0]
        if fun == "dequeue":
            state.pop(0)
        return state, {"empty": False, "value": answer}
    if fun == "snapshot":
        return state, state.copy()
    found = any(eq(item, args["value"]) for item in state)
    if fun == "contains":
        return state, found
    if fun == "add":
        if not found:
            state.append(args["value"])
            state.sort(key=lambda v: json.dumps(v, sort_keys=True, separators=(",", ":")))
        return state, not found
    return [item for item in state if not eq(item, args["value"])], found


def oracle(records):
    calls, responses = {}, {}
    for index, event in enumerate(records[1:], 1):
        if event["type"] == "invoke":
            calls[event["id"]] = (index, event)
        else:
            responses[event["id"]] = (index, event)
    required = [oid for oid in calls if responses.get(oid, (0, {}))[1].get("type") in ("ok", "fail")]
    optional = [oid for oid in calls if oid not in required]
    for size in range(len(optional) + 1):
        for included in itertools.combinations(optional, size):
            for order in itertools.permutations(required + list(included)):
                position = {oid: i for i, oid in enumerate(order)}
                bad = False
                for a in required:
                    for b in order:
                        if responses[a][0] < calls[b][0] and position[a] >= position[b]:
                            bad = True
                            break
                    if bad:
                        break
                if bad:
                    continue
                state = deepcopy(records[0]["initial"])
                if records[0]["model"] == "set":
                    state.sort(key=lambda v: json.dumps(v, sort_keys=True, separators=(",", ":")))
                for oid in order:
                    completion = responses.get(oid, (0, {}))[1]
                    if completion.get("type") == "fail":
                        continue
                    state, result = sequential(records[0]["model"], state, calls[oid][1])
                    if completion.get("type") == "ok" and not eq(result, completion["result"]):
                        break
                else:
                    return True
    return False
