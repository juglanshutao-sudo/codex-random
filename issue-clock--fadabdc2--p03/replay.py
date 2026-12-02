"""Chronological checker independent of heuristic and exact scheduling internals."""

MASK = (1 << 32) - 1


def source_outputs(graph):
    values = []
    consumed = set()
    for node in graph:
        consumed.update(node["args"])
        args = [values[p] for p in node["args"]]
        if node["op"] == "const":
            raw = node["value"]
        elif node["op"] == "mul":
            raw = args[0] * args[1]
        elif node["op"] == "add":
            raw = sum(args)
        else:
            raw = args[0] ^ args[1]
        values.append(raw & MASK)
    return {str(i): val for i, val in enumerate(values) if i not in consumed}


def replay(graph, latencies, trace, budget):
    if len(trace) != len(graph):
        raise ValueError("trace must issue each node once")
    pending_results = {}
    completed = {}
    last_cycle = -1
    starts = {}
    last_read = {}
    finishes = {}
    for node_id, cycle in trace:
        if type(cycle) is not int or cycle <= last_cycle:
            raise ValueError("cycles must increase from zero or later")
        if type(node_id) is not int or not 0 <= node_id < len(graph) or node_id in starts:
            raise ValueError("invalid or duplicate issue")
        for p, (retirement, value) in list(pending_results.items()):
            if retirement <= cycle:
                completed[p] = value
                del pending_results[p]
        node = graph[node_id]
        if any(p not in completed for p in node["args"]):
            raise ValueError(f"node {node_id} reads before predecessor retirement")
        inputs = [completed[p] for p in node["args"]]
        if not inputs:
            result = node["value"]
        else:
            a, b = inputs
            operations = {"add": int.__add__, "xor": int.__xor__, "mul": int.__mul__}
            result = operations[node["op"]](a, b)
        finish = cycle + latencies[node["op"]]
        pending_results[node_id] = (finish, result % (2**32))
        starts[node_id] = cycle
        finishes[node_id] = finish
        for p in node["args"]:
            last_read[p] = cycle
        last_cycle = cycle
    completed.update({i: value for i, (_, value) in pending_results.items()})
    outputs = {str(i): completed[i] for i in sorted(starts.keys() - last_read.keys())}
    if outputs != source_outputs(graph):
        raise ValueError("sink values differ from source interpreter")
    events = []
    for i, t in trace:
        pressure = sum(s <= t < last_read.get(p, s) for p, s in starts.items())
        events.append({"node": i, "issue": t, "finish": finishes[i], "live_after": pressure})
    peak = max(e["live_after"] for e in events)
    length = max(finishes.values())
    return {"makespan": length, "peak": peak, "excess": max(0, peak - budget),
            "internal_stalls": last_cycle + 1 - len(graph), "trailing_stalls": length - last_cycle - 1,
            "outputs": outputs, "events": events}
