"""Field lineage and final reference impact for one selected merged entity."""
from collections import defaultdict, deque
from eaf_graph import ANN, SLOT, require
from merge import SIDES

REFS = (("ANNOTATION_REF",ANN),("PREVIOUS_ANNOTATION",ANN),
        ("TIME_SLOT_REF1",SLOT),("TIME_SLOT_REF2",SLOT))


def trace(key, docs, graph, report, notes):
    rename = report["B_id_map"]
    inverse = {v:k for k,v in rename.items()}
    inputs = {}
    for side, doc in zip(SIDES,docs):
        before = key
        if side == "B":
            before = inverse.get(key, None if key in rename else key)
        if before in doc.graph:
            inputs[side] = {"original_key":before, "value":doc.graph[before]}
    require(key in graph or inputs, "unknown entity: "+key)
    require(not report["conflicts"], "resolve the case before tracing the final graph")
    outgoing, incoming = defaultdict(list), defaultdict(list)
    for src, data in graph.items():
        for field,prefix in REFS:
            if field in data:
                dest = prefix + data[field]
                outgoing[src].append(dict(field=field,to=dest))
                incoming[dest].append(dict(field=field,entity=src))
    seen, queue = {key}, deque([(key,0)])
    impact = []
    while queue:
        entity, depth = queue.popleft()
        for edge in sorted(incoming[entity], key=lambda e:(e["entity"],e["field"])):
            child = edge["entity"]
            if child not in seen:
                seen.add(child)
                impact.append(dict(entity=child,distance=depth+1))
                queue.append((child,depth+1))
    events = []
    for item in report["provenance"]:
        if item["path"].startswith(key+"/") or key in item.get("keys",[]):
            event = dict(item)
            if item["path"] in notes:
                event["note"] = notes[item["path"]]
            events.append(event)
    return dict(key=key,result=graph.get(key),inputs=inputs,events_in_application_order=events,
                final_references=outgoing[key],direct_dependents=incoming[key],affected_entities=impact)
