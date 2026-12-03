"""Three-way entity/field merge and replay of structural decisions."""
from copy import deepcopy
import hashlib
import json

from eaf_graph import ANN, SLOT, Invalid, issues, require

SIDES = ("base","A","B")


def separate_new_ids(graphs, reserved):
    base, a, b = graphs
    renames = {}
    if a == b:
        return renames
    # Entity keys stay typed, but their XML identifiers share one namespace.
    # An existing ancestor identity is retained. A conflicting replacement may
    # later require a structural decision if both names survive field merging.
    taken = set(reserved) | {k.split("/",1)[1] for graph in graphs for k in graph}
    a_names = {k.split("/",1)[1] for k in a}
    for old in sorted(set(b) - set(base)):
        kind, name = old.split("/",1)
        if name not in a_names:
            continue
        candidate = name + "_B"
        while candidate in taken:
            candidate += "_"
        renames[old] = kind + "/" + candidate
        taken.add(candidate)
    for old,new in renames.items():
        b[new] = b.pop(old)
    for data in b.values():
        for field, prefix in (("ANNOTATION_REF",ANN),("PREVIOUS_ANNOTATION",ANN),("TIME_SLOT_REF1",SLOT),("TIME_SLOT_REF2",SLOT)):
            if field in data:
                key = prefix + data[field]
                data[field] = renames.get(key,key)[len(prefix):]
    return renames


def location(g, k):
    v = g.get(k)
    if v is None: return None
    if k.startswith(SLOT): return {"ms":v["ms"]}
    tier, ancestor = v["tier"], v
    while "ANNOTATION_REF" in ancestor:
        ancestor = g.get(ANN+ancestor["ANNOTATION_REF"],{})
    refs = [ancestor.get(f) for f in ("TIME_SLOT_REF1","TIME_SLOT_REF2")]
    ms = [g.get(SLOT+s,{}).get("ms") if s else None for s in refs]
    return {"tier":tier,"interval_ms":ms}


def merge(docs, choices):
    require(isinstance(choices,dict) and all(s in SIDES for s in choices.values()), "choice values must be base, A or B")
    require(all(d.signature==docs[0].signature for d in docs), "media, hierarchy or metadata differ; reconcile source headers/tier schema before merging")
    graphs = [deepcopy(d.graph) for d in docs]
    renames = separate_new_ids(graphs, docs[0].reserved)
    result, history, pending, used = {}, [], [], set()

    def record(path, values, keys, reason):
        left, a, b = values
        if a == b: source = "A+B"
        elif a == left: source = "B"
        elif b == left: source = "A"
        else:
            if path not in choices:
                pending.append({"id":path, "reason":reason, "values":dict(zip(SIDES,values)),
                                "where":{s:{k:location(g,k) for k in keys} for s,g in zip(SIDES,graphs)}})
                return left
            source = choices[path]
            used.add(path)
            reason = "decision"
        history.append({"path":path,"source":source,"action":reason})
        return values[1] if source=="A+B" else values[SIDES.index(source)]

    for k in sorted(set.union(*(set(g) for g in graphs))):
        values = [g.get(k) for g in graphs]
        if any(v is None for v in values):
            v = record(k+"/@entity",values,[k],"entity")
        else:
            v = {}
            for f in sorted(set.union(*(set(v) for v in values))):
                picked = record(k+"/"+f,[v.get(f) for v in values],[k],"field")
                if picked is not None: v[f] = picked
        if v is not None: result[k] = deepcopy(v)
    # A structural resolution copies the displayed witness keys from one valid input.
    # Check again after each choice because a shared time slot can affect other tiers.
    seen = set()
    while not pending:
        problems = issues(result, docs[0].tiers)
        if not problems: break
        witness = problems[0]
        keys = set(witness["keys"])
        if witness["reason"] == "parent-containment":
            for g in graphs:
                for k in list(keys):
                    if not k.startswith(ANN) or k not in g: continue
                    parent_tier = docs[0].tiers[g[k]["tier"]][1]
                    if not parent_tier: continue
                    s,e = location(g,k)["interval_ms"]
                    for pk,p in g.items():
                        if p.get("tier") == parent_tier:
                            ps,pe = location(g,pk)["interval_ms"]
                            if ps <= s and e <= pe:
                                keys.update([pk,SLOT+p["TIME_SLOT_REF1"],SLOT+p["TIME_SLOT_REF2"]])
        keys = sorted(keys)
        signature = json.dumps([witness,[(k,result.get(k)) for k in keys]],sort_keys=True).encode()
        path = "graph/"+witness["reason"]+"/"+hashlib.sha256(signature).hexdigest()[:12]
        require(path not in seen, "structural choices form a cycle; reopen the case and revise a previous choice")
        seen.add(path)
        alternatives = {s:{k:g.get(k) for k in keys} for s,g in zip(SIDES,graphs)}
        if path not in choices:
            pending.append({"id":path,"reason":witness["reason"],"values":alternatives,
                            "where":{s:{k:location(g,k) for k in keys} for s,g in zip(SIDES,graphs)}})
            break
        side = choices[path]
        for k,v in alternatives[side].items():
            if v is None: result.pop(k,None)
            else: result[k] = deepcopy(v)
        used.add(path)
        history.append({"path":path,"source":side,"action":"replace-witness","keys":keys})
    require(not (set(choices)-used), "stale or unknown decisions: " + ", ".join(sorted(set(choices)-used)))
    return result, {"conflicts":pending,"B_id_map":renames,"provenance":history}
